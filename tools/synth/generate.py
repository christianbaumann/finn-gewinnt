"""Erzeugt künstliche Testsätze, lesbar für `evaluate` und `report`, braucht die Gruppe `synth`.

Als leere Scheiben dienen echte Aufnahmen aus `<data>/turns*` mit ganzen Bildern. Zugeschnittene
entfallen: Ihnen fehlt der Rand, in den die Flights randnaher Darts ragen. Je Problemfall und
Teil wechseln sich die Aufbauten (Kalibrierungen) ab.

Der Zielordner entsteht erst, wenn alle Aufnahmen fertig sind, vorher liegt alles in `<out>.tmp`.

```sh
uv run --group synth python -m tools.synth.generate referenz schwierig --count 120 --seed 1 \
    --data data --out data/synth/referenz-schwierig
```
"""

import argparse
import json
import shutil
import sys
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from functools import partial
from pathlib import Path

import numpy as np

from finn_gewinnt import storage
from finn_gewinnt.cameras.source import CameraError, RecordingError
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.vision.scene import Shot
from tools.synth.camera import camera_from
from tools.synth.compose import render_throw
from tools.synth.model import REFERENCE_DART, DartSpec
from tools.synth.throws import CASES, RealTurns, load_real, plan_case, plan_real
from tools.synth.variants import traits, variants

SETS = ("referenz", "varianten")
PARTS = ("schwierig", "wie-echt")
# Jedes Rendern nutzt schon mehrere Kerne
JOBS = 6


@dataclass(frozen=True)
class Job:
    name: str  # Ordner der Aufnahme
    part: str
    case: str | None
    spec: DartSpec
    seed: int
    source: Path  # Aufnahme, deren leere Scheibe und Kalibrierung dient


def _seed(*entropy: int) -> int:
    return int(np.random.SeedSequence(entropy).generate_state(1)[0])


def empty_sources(data: Path) -> list[list[Path]]:
    """Aufnahmen mit ganzen Bildern, deren erster Dart ein Vorher-Bild hat, je Aufbau."""
    setups: dict[str, list[Path]] = {}
    for meta_path in sorted(data.glob("turns*/*/meta.json")):
        if meta_path.parent.suffix == ".tmp":
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        # Ohne ein einziges Bild fehlt "cameras"
        cameras = meta.get("cameras", {})
        full = all(c["crop_offset"] == [0, 0] for c in cameras.values())
        if cameras and full and meta["darts"] and meta["darts"][0]["before"]:
            setup = json.dumps([cameras[name]["board_to_image"] for name in sorted(cameras)])
            setups.setdefault(setup, []).append(meta_path.parent)
    if not setups:
        raise RecordingError(f"Keine Aufnahme mit ganzen Bildern in {data}/turns*.")
    return list(setups.values())


def plan_jobs(
    name: str, part: str, count: int, seed: int, sources: Sequence[Sequence[Path]]
) -> list[Job]:
    """`count` Aufnahmen, schwierige zu gleichen Teilen je Problemfall."""
    cases = CASES if part == "schwierig" else (None,)
    per_case, rest = divmod(count, len(cases))
    if rest or per_case < 1:
        raise ValueError(f"Anzahl {count} ist kein Vielfaches von {len(cases)} Problemfällen.")
    key = (seed, SETS.index(name), PARTS.index(part))
    # Je Aufbau gemischt, so verteilen sich die leeren Scheiben über die Tageszeit
    rng = np.random.default_rng(key)
    shuffled = [[setup[i] for i in rng.permutation(len(setup))] for setup in sources]
    used = [0] * len(shuffled)
    jobs = []
    for case_number, case in enumerate(cases):
        if name == "varianten":
            specs = variants(per_case, _seed(*key, case_number))
        else:
            specs = [REFERENCE_DART] * per_case
        for number, spec in enumerate(specs):
            # Bei ungerader Anzahl beginnt jeder zweite Fall mit dem nächsten Aufbau
            setup = (case_number + number) % len(shuffled)
            source = shuffled[setup][used[setup] % len(shuffled[setup])]
            used[setup] += 1
            index = len(jobs)
            jobs.append(
                Job(f"{index + 1:03d}", part, case, spec, _seed(*key, case_number, number), source)
            )
    return jobs


def write_turn(job: Job, out: Path, real: RealTurns) -> str:
    """Rendert die Aufnahme und speichert sie mit dem geplanten Einstich als bestätigtem."""
    saved = storage.load_calibrations(job.source)
    calibrations = {name: c for name, (_, c) in saved.items()}
    ids = {name: unique_id for name, (unique_id, _) in saved.items()}
    meta = json.loads((job.source / storage.META_FILE).read_text(encoding="utf-8"))
    photos = storage.load_images(job.source, meta["darts"][0]["before"])
    if job.case:
        cameras = [camera_from(c).position for c in calibrations.values()]
        planned = plan_case(job.case, job.spec, cameras, job.seed)
    else:
        planned = plan_real(real, job.spec, job.seed)

    def render(count: int):
        darts = [(job.spec, placement) for placement in planned.poses(count)]
        # Je Stand eigenes Rauschen
        return render_throw(photos, calibrations, darts, seed=job.seed * 8 + count)

    empty = before = render(0)
    darts = []
    for count, placement in enumerate(planned.placements, start=1):
        after = render(count)
        # Ohne verrutschte Kamera wertet `Scene` alle aus
        shot = Shot(before, after, empty, tuple(calibrations))
        darts.append((Dart(placement.point, by_hand=True), shot, False))
        before = after
    folder = out / job.name
    storage.save_turn(folder, darts, ids, calibrations, verified=True)
    path = folder / storage.META_FILE
    written = json.loads(path.read_text(encoding="utf-8"))
    written["synth"] = {
        "part": job.part,
        "case": job.case,
        "spec": asdict(job.spec) | {"traits": traits(job.spec)},
        "seed": job.seed,
        "source": f"{job.source.parent.name}/{job.source.name}",
    }
    path.write_text(json.dumps(written, indent=2), encoding="utf-8")
    return job.name


def generate(
    name: str, part: str, count: int, seed: int, data: Path, out: Path, jobs: int = JOBS
) -> None:
    if out.exists():
        raise RecordingError(f"{out} gibt es schon. Bitte löschen oder anderen Ordner wählen.")
    planned = plan_jobs(name, part, count, seed, empty_sources(data))
    real = []
    if part == "wie-echt":
        real = load_real(sorted(p for p in data.glob("turns*") if p.is_dir()))
    draft = out.with_name(f"{out.name}.tmp")
    shutil.rmtree(draft, ignore_errors=True)
    draft.mkdir(parents=True)
    write = partial(write_turn, out=draft, real=real)

    def report(results) -> None:
        for number, done in enumerate(results, start=1):
            print(f"{number}/{len(planned)}: {done}", flush=True)

    if jobs == 1:
        report(map(write, planned))
    else:
        with ProcessPoolExecutor(jobs) as pool:
            report(pool.map(write, planned))
    draft.rename(out)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tools.synth.generate", description=__doc__)
    parser.add_argument("set", choices=SETS, help="Darts")
    parser.add_argument("part", choices=PARTS)
    parser.add_argument("--count", type=int, required=True, help="Aufnahmen")
    parser.add_argument("--seed", type=int, required=True, help="Startwert")
    parser.add_argument("--out", type=Path, required=True, help="Zielordner, darf nicht bestehen")
    parser.add_argument("--data", type=Path, default=Path("data"), help="Ordner mit turns*")
    parser.add_argument("--jobs", type=int, default=JOBS, help="parallele Prozesse")
    args = parser.parse_args(argv)
    try:
        generate(args.set, args.part, args.count, args.seed, args.data, args.out, args.jobs)
    except (CameraError, OSError, ValueError) as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
