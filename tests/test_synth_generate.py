import json
import os
import subprocess
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pytest
from sequence import Clock, calibrations, throw

from finn_gewinnt import accuracy, storage
from finn_gewinnt.domain.board import BoardPoint, score_at
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.vision.scene import NewDart, Scene, Shot
from tools.synth import generate, report
from tools.synth.camera import camera_from
from tools.synth.model import REFERENCE_DART
from tools.synth.throws import CASES, RealDart, plan_case, plan_real
from tools.synth.variants import traits, variants

ROOT = Path(__file__).resolve().parents[1]
CALIBRATIONS = calibrations()
EMPTY = throw(1, "before")
REAL = [tuple(RealDart(BoardPoint(x, y), 20.0, 30.0) for x, y in ((0, 100), (60, -40), (-90, 10)))]


def shifted(calibration):
    """Ein anderer Aufbau: die Scheibe einige Pixel weiter rechts."""
    matrix = np.array([[1.0, 0, 8], [0, 1, 0], [0, 0, 1]]) @ calibration.board_to_image
    return Calibration(matrix, calibration.size)


def record(folder, calibrations_, first_dart_has_images=True):
    ids = {name: name for name in calibrations_}
    shot = Shot(EMPTY, EMPTY, EMPTY, tuple(EMPTY)) if first_dart_has_images else None
    darts = [(Dart(BoardPoint(0, 0), by_hand=True), shot, False)]
    storage.save_turn(folder, darts, ids, calibrations_, verified=True)
    return folder


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    """Zwei Aufbauten mit ganzen Bildern, dazu eine zugeschnittene und eine ohne erstes Bild."""
    data = tmp_path_factory.mktemp("data")
    other = {name: shifted(c) for name, c in CALIBRATIONS.items()}
    for number in (1, 2):
        record(data / "turns-check" / f"a{number}", CALIBRATIONS)
        record(data / "turns-check2" / f"b{number}", other)
    record(data / "turns" / "ohne-bild", CALIBRATIONS, first_dart_has_images=False)
    cropped = record(data / "turns" / "zugeschnitten", CALIBRATIONS) / "meta.json"
    meta = json.loads(cropped.read_text(encoding="utf-8"))
    meta["cameras"]["cam2"]["crop_offset"] = [74, 70]
    cropped.write_text(json.dumps(meta), encoding="utf-8")
    return data


def names(setups):
    return sorted(sorted(folder.name for folder in setup) for setup in setups)


def test_only_full_frames_serve_as_empty_boards_grouped_by_setup(data):
    assert names(generate.empty_sources(data)) == [["a1", "a2"], ["b1", "b2"]]


def test_hard_throws_cover_each_case_and_setup_equally(data):
    sources = generate.empty_sources(data)

    jobs = generate.plan_jobs("varianten", "schwierig", 24, 5, sources)

    assert Counter(j.case for j in jobs) == dict.fromkeys(CASES, 4)
    assert len({j.name for j in jobs}) == len({j.seed for j in jobs}) == 24
    for number, case in enumerate(CASES):
        of_case = [j for j in jobs if j.case == case]
        assert sorted(j.source.name for j in of_case) == ["a1", "a2", "b1", "b2"]
        # Je Fall ein eigener Aufruf, damit jeder Wert in jedem Fall gleich oft vorkommt
        seed = generate._seed(5, 1, 0, number)
        assert [j.spec for j in of_case] == variants(4, seed)
    assert jobs == generate.plan_jobs("varianten", "schwierig", 24, 5, sources)
    other = generate.plan_jobs("varianten", "schwierig", 24, 6, sources)
    assert {j.seed for j in other}.isdisjoint(j.seed for j in jobs)


def test_reference_throws_use_the_reference_dart_and_real_ones_have_no_case(data):
    jobs = generate.plan_jobs("referenz", "wie-echt", 3, 5, generate.empty_sources(data))

    assert [(j.case, j.spec) for j in jobs] == [(None, REFERENCE_DART)] * 3


def test_uneven_count_is_rejected(data):
    with pytest.raises(ValueError, match="Vielfaches"):
        generate.plan_jobs("referenz", "schwierig", 8, 1, generate.empty_sources(data))


@pytest.fixture
def rendered(monkeypatch):
    """Ersetzt das Rendern: Im ersten Pixel stehen Anzahl der Darts und Startwert."""
    calls = []

    def fake(photos, calibrations_, darts, *, seed):
        calls.append(([placement for _, placement in darts], seed))
        images = {name: photo.copy() for name, photo in photos.items()}
        for image in images.values():
            image[0, 0] = (len(darts), seed % 251, 0)
        return images

    monkeypatch.setattr(generate, "render_throw", fake)
    return calls


def marks(folder, label):
    return {tuple(image[0, 0]) for image in storage.load_images(folder, label).values()}


def test_images_show_the_poses_before_and_after_each_dart(data, tmp_path, rendered):
    job = next(
        j
        for j in generate.plan_jobs("referenz", "schwierig", 6, 3, generate.empty_sources(data))
        if j.case == "angestoßen"
    )

    generate.write_turn(job, tmp_path, [])

    cameras = [camera_from(c).position for _, c in storage.load_calibrations(job.source).values()]
    planned = plan_case("angestoßen", REFERENCE_DART, cameras, job.seed)
    assert [placements for placements, _ in rendered] == [
        list(planned.poses(count)) for count in range(4)
    ]
    assert [seed for _, seed in rendered] == [job.seed * 8 + count for count in range(4)]
    folder = tmp_path / job.name
    verified, darts = storage.load_turn(folder)
    assert verified
    assert [d.point for d in darts] == [p.point for p in planned.placements]
    assert [d.field for d in darts] == [score_at(p.point).label for p in planned.placements]
    assert all(d.by_hand and d.changed == ("cam1", "cam2", "cam3") for d in darts)
    assert {d.empty for d in darts} == {"empty1"}
    assert marks(folder, "empty1") == marks(folder, darts[0].before)
    for number, dart in enumerate(darts):
        assert {m[0] for m in marks(folder, dart.before)} == {number}
        assert {m[0] for m in marks(folder, dart.after)} == {number + 1}
    for first, second in zip(darts, darts[1:], strict=False):
        assert marks(folder, first.after) == marks(folder, second.before)
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    assert meta["synth"] == {
        "part": "schwierig",
        "case": "angestoßen",
        "spec": asdict(REFERENCE_DART) | {"traits": traits(REFERENCE_DART)},
        "seed": job.seed,
        "source": f"{job.source.parent.name}/{job.source.name}",
    }


def test_throws_like_real_ones_follow_the_real_turns(data, tmp_path, rendered, monkeypatch):
    loaded = []
    monkeypatch.setattr(generate, "load_real", lambda folders: loaded.append(folders) or REAL)

    generate.generate("referenz", "wie-echt", 2, 3, data, tmp_path / "out", jobs=1)

    assert loaded == [[data / "turns", data / "turns-check", data / "turns-check2"]]
    meta = json.loads((tmp_path / "out" / "001" / "meta.json").read_text(encoding="utf-8"))
    assert meta["synth"]["case"] is None
    planned = plan_real(REAL, REFERENCE_DART, meta["synth"]["seed"])
    _, darts = storage.load_turn(tmp_path / "out" / "001")
    assert [d.point for d in darts] == [p.point for p in planned.placements]


def test_an_aborted_run_leaves_no_finished_set(data, tmp_path, rendered, monkeypatch):
    fake = generate.render_throw

    def failing(*args, **kwargs):
        if len(rendered) == 6:
            raise OSError("Platte voll")
        return fake(*args, **kwargs)

    out = tmp_path / "out"
    monkeypatch.setattr(generate, "render_throw", failing)
    with pytest.raises(OSError, match="Platte voll"):
        generate.generate("referenz", "schwierig", 6, 1, data, out, jobs=1)
    assert not out.exists()
    assert (tmp_path / "out.tmp" / "001").exists()

    monkeypatch.setattr(generate, "render_throw", fake)
    generate.generate("referenz", "schwierig", 6, 1, data, out, jobs=1)
    assert sorted(p.name for p in out.iterdir()) == [f"{n:03d}" for n in range(1, 7)]
    assert not (tmp_path / "out.tmp").exists()


def test_an_existing_set_is_not_overwritten(data, tmp_path, rendered, capsys):
    args = ["referenz", "schwierig", "--count", "6", "--seed", "1", "--jobs", "1"]

    assert generate.main([*args, "--data", str(data), "--out", str(tmp_path)]) == 1

    assert "gibt es schon" in capsys.readouterr().err
    assert not rendered


def command(data, out, jobs, seed):
    args = ["varianten", "schwierig", "--count", "6", "--seed", str(seed), "--jobs", str(jobs)]
    subprocess.run(
        [sys.executable, "-m", "tools.synth.generate", *args, "--data", data, "--out", out],
        cwd=ROOT,
        env=os.environ | {"PYTHONPATH": str(ROOT)},
        check=True,
        capture_output=True,
    )
    return out


def contents(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.glob("*/*")}


@pytest.fixture(scope="module")
def generated(data, tmp_path_factory):
    pytest.importorskip("mitsuba", reason="Gruppe synth fehlt")
    return command(data, tmp_path_factory.mktemp("synth") / "out", jobs=3, seed=2)


def test_same_seed_gives_same_files_with_any_number_of_processes(data, generated, tmp_path):
    again = command(data, tmp_path / "again", jobs=1, seed=2)

    assert contents(again) == contents(generated)


def test_evaluate_and_report_read_the_set(generated):
    evaluation = accuracy.evaluate(generated)

    assert len(evaluation.throws) == 18
    assert (evaluation.bounces, evaluation.removed, evaluation.unverified) == (0, 0, 0)
    synth = report.load_synth(generated, evaluation.throws)
    assert Counter(entry["case"] for entry in synth.values()) == dict.fromkeys(CASES, 3)
    assert "spec.traits.flight_color" in synth["001 Dart 1"]


def test_saved_shots_are_what_the_live_scene_delivers(generated):
    folder = generated / "001"
    _, darts = storage.load_turn(folder)
    saved = storage.load_calibrations(folder)
    scene = Scene({name: c for name, (_, c) in saved.items()})
    clock, events = Clock(), []

    for label in (darts[0].empty, darts[0].after):
        for frames in clock.frames(storage.load_images(folder, label)):
            events.append(scene.update(frames))

    (event,) = [e for e in events if e]
    assert isinstance(event, NewDart)
    assert event.shot.changed == darts[0].changed
