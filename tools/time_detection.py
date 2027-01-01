"""Vergleicht Rechenzeit, Anzeigezeit und Ergebnisse zweier Stände.

    uv run python tools/time_detection.py --before <alter Checkout> [--turns <Ordner> ...]

Jeder Lauf eines Stands ist ein eigener Prozess (`--worker`) in der Umgebung seines Checkouts.
Dieses Skript und die Bilder aus `tests/fixtures` kommen immer aus dem eigenen Checkout,
`finn_gewinnt` aus dem gemessenen. Daher nur Schnittstellen nutzen, die jeder Stand hat,
und `finn_gewinnt` erst im Worker importieren.
"""

import argparse
import contextlib
import fnmatch
import json
import logging
import math
import os
import random
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
# Reihenfolge, in der die Würfe für die Anzeige genommen werden
FIXTURE_PATTERNS = ("dart-*", "real-*", "synth-*")
BEFORE, AFTER = "vorher", "nachher"
RUNS = 3
THROWS = 21
FRAME_S = 1 / 30
# Ruhebilder je Kalibrierung für Scene.update
QUIET_FRAMES = 30
QUIET_CALIBRATIONS = 3
# Ältester Abfragetakt, darüber wird der Zeitpunkt des Einstichs gestreut
POLL_SPREAD_S = 0.1
SETTLE_S = 0.2
READY_TIMEOUT_S = 30.0
SHOW_TIMEOUT_MS = 5_000
EXIT_DIFFERENT, EXIT_FAILED, EXIT_NO_BROWSER = 1, 2, 3
NO_BROWSER_MESSAGE = (
    "Chromium fehlt. Installieren mit `uv run playwright install chromium` im Ordner des Stands"
    " '{name}', oder ohne Anzeige messen mit --no-browser."
)
SHOWN_FIELD = "document.querySelector('#darts tr td:nth-child(2)')?.textContent"


class UsageError(Exception):
    pass


# Auswahl der Würfe (ohne finn_gewinnt)


def _fixture_folders(only: list[str]) -> list[Path]:
    folders = [f for pattern in FIXTURE_PATTERNS for f in sorted(FIXTURES.glob(pattern))]
    return [f for f in folders if not only or any(fnmatch.fnmatch(f.name, p) for p in only)]


def _cases(folder: Path, name: str) -> list[dict]:
    """Je Dart mit Bildern ein Eintrag. `number` fehlt bei den Würfen aus tools/record.py."""
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    if "darts" not in meta:
        return [{"name": name, "folder": str(folder), "number": None, "expected": meta["expected"]}]
    return [
        {
            "name": f"{name} Dart {number + 1}",
            "folder": str(folder),
            "number": number,
            "expected": (dart["confirmed"] or {}).get("field"),
        }
        for number, dart in enumerate(meta["darts"])
        if dart["before"] and dart["after"]
    ]


def collect_cases(only: list[str], turns: list[Path]) -> tuple[list[dict], list[dict]]:
    """Alle Würfe und die mit Bildern aus tests/fixtures, die für die Anzeige taugen."""
    fixtures = [c for f in _fixture_folders(only) for c in _cases(f, f.name)]
    recorded = []
    for root in turns:
        found = [
            case
            for meta in sorted(root.resolve().glob("*/meta.json"))
            # Rest eines abgebrochenen Speicherns
            if meta.parent.suffix != ".tmp"
            for case in _cases(meta.parent, f"{root.name}/{meta.parent.name}")
        ]
        if not found:
            raise UsageError(f"Keine Aufnahmen mit Bildern in {root.name}.")
        recorded += found
    if not fixtures + recorded:
        raise UsageError("Keine Würfe ausgewählt.")
    return fixtures + recorded, [c for c in fixtures if c["expected"] is not None]


# Worker: läuft im Checkout des gemessenen Stands


def _load(case: dict) -> tuple[dict, dict, dict, dict | None, list[str]]:
    """Kalibrierungen, Bilder davor, danach, leere Scheibe und veränderte Kameras."""
    from finn_gewinnt import storage

    folder = Path(case["folder"])
    saved = storage.load_calibrations(folder)
    calibrations = {name: calibration for name, (_, calibration) in saved.items()}
    if case["number"] is None:
        before, after = (storage.load_images(folder, label) for label in ("before", "after"))
        return calibrations, before, after, None, list(after)
    _, darts = storage.load_turn(folder)
    dart = darts[case["number"]]
    before, after, empty = (
        storage.load_images(folder, label) for label in (dart.before, dart.after, dart.empty)
    )
    return calibrations, before, after, empty, list(dart.changed)


def _frames(images: dict, timestamp: float):
    from finn_gewinnt.cameras.source import Frame, FrameSet

    return FrameSet(tuple(Frame(name, image, timestamp) for name, image in images.items()))


def _time_quiet(cases: list[dict]) -> list[float]:
    """Sekunden je `Scene.update`, wenn sich nichts bewegt."""
    from finn_gewinnt.vision.scene import Phase, Scene

    seconds, seen = [], []
    for case in cases:
        calibrations, before, *_ = _load(case)
        matrices = [c.board_to_image.tolist() for c in calibrations.values()]
        if matrices in seen:
            continue
        seen.append(matrices)
        scene = Scene(calibrations)
        clock = 0.0
        while scene.phase is not Phase.QUIET:
            clock += FRAME_S
            scene.update(_frames(before, clock))
        for _ in range(QUIET_FRAMES):
            clock += FRAME_S
            frames = _frames(before, clock)
            start = time.perf_counter()
            scene.update(frames)
            seconds.append(time.perf_counter() - start)
        if len(seen) == QUIET_CALIBRATIONS:
            break
    return seconds


def _recognize(cases: list[dict]) -> tuple[list[float], dict[str, list[str]]]:
    """Sekunden je `recognize` und je Wurf Feld und Status."""
    from finn_gewinnt.domain.board import score_at
    from finn_gewinnt.vision.scene import recognize

    seconds, results = [], {}
    for index, case in enumerate(cases):
        calibrations, before, after, empty, changed = _load(case)
        if index == 0:  # Der erste Aufruf richtet OpenCV ein
            recognize(before, after, empty, calibrations, changed)
        start = time.perf_counter()
        hit = recognize(before, after, empty, calibrations, changed).hit
        seconds.append(time.perf_counter() - start)
        field = score_at(hit.point).label if hit else "-"
        results[case["name"]] = [field, hit.confidence.value if hit else "-"]
    return seconds, results


class _Cameras:
    """Liefern wie `LiveCameras` das nächste Bild nach dem Aufruf, mit 30 fps."""

    def __init__(self, before: dict, after: dict):
        self._images, self._after = before, after
        self._start = time.perf_counter()
        self._switch_at = math.inf
        self.shown_at: float | None = None  # erstes Bild mit Dart

    def show_dart(self, delay: float) -> None:
        self._switch_at = time.perf_counter() + delay

    def read(self):
        now = time.perf_counter()
        due = self._start + (math.floor((now - self._start) / FRAME_S) + 1) * FRAME_S
        time.sleep(due - now)
        now = time.perf_counter()
        if due < self._switch_at:
            return _frames(self._images, now)
        if self.shown_at is None:
            # Erstes Bild der Kamera mit Dart, auch wenn die Auswertung es ausgelassen hat.
            # Sonst verlöre der langsamere Stand diese Zeit aus der Messung
            first = math.ceil((self._switch_at - self._start) / FRAME_S)
            self.shown_at = self._start + first * FRAME_S
        return _frames(self._after, now)


@contextlib.contextmanager
def _serve(session):
    import uvicorn

    from finn_gewinnt.web.live_app import create_live_app

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    config = uvicorn.Config(create_live_app(session), log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, args=([sock],), daemon=True)
    thread.start()
    try:
        while not server.started:
            if not thread.is_alive():
                raise RuntimeError("Der Server ist nicht gestartet.")
            time.sleep(0.01)
        yield f"http://127.0.0.1:{sock.getsockname()[1]}"
    finally:
        server.should_exit = True
        thread.join()
        sock.close()


def _served_live_js() -> str:
    """`live.js`, wie der Server dieses Stands es ausliefert."""
    from finn_gewinnt.web.session import LiveSession

    with (
        tempfile.TemporaryDirectory() as turns,
        _serve(LiveSession(None, {}, Path(turns), {})) as url,
    ):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"{url}/live.js", timeout=READY_TIMEOUT_S) as response:
            return response.read().decode("utf-8")


def _time_display(browser, case: dict, delay: float) -> tuple[float | None, str]:
    """Sekunden vom ersten Bild mit Dart bis zum Treffer im Browser, und das gezeigte Feld."""
    from playwright.sync_api import TimeoutError as BrowserTimeout

    from finn_gewinnt.web.session import LiveSession

    calibrations, before, after, *_ = _load(case)
    cameras = _Cameras(before, after)
    ids = {name: name for name in calibrations}
    with tempfile.TemporaryDirectory() as turns:
        session = LiveSession(cameras, calibrations, Path(turns), ids)
        with _serve(session) as url:
            session.start()
            page = browser.new_page()
            try:
                page.goto(url)
                page.wait_for_selector("#darts tr", timeout=READY_TIMEOUT_S * 1000)
                deadline = time.monotonic() + READY_TIMEOUT_S
                while session.snapshot()["phase"] != "ruhig":
                    if time.monotonic() > deadline:
                        raise RuntimeError(f"{case['name']}: Die Szene wird nicht ruhig.")
                    time.sleep(0.01)
                cameras.show_dart(delay)
                try:
                    page.wait_for_function(SHOWN_FIELD, timeout=SHOW_TIMEOUT_MS + delay * 1000)
                except BrowserTimeout:
                    return None, "nicht angezeigt"
                seen = time.perf_counter()
                return seen - cameras.shown_at, page.evaluate(SHOWN_FIELD)
            finally:
                page.close()
                session.stop()


@contextlib.contextmanager
def _browser(name: str, wanted: bool):
    if not wanted:
        yield None
        return
    from playwright.sync_api import Error, sync_playwright

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except Error:
            print(NO_BROWSER_MESSAGE.format(name=name), file=sys.stderr)
            sys.exit(EXIT_NO_BROWSER)
        try:
            yield browser
        finally:
            browser.close()


def work(job_file: Path) -> None:
    import finn_gewinnt

    job = json.loads(job_file.read_text(encoding="utf-8"))
    # Schwarze Kamerabilder mancher Würfe sind hier bekannt und keine Meldung wert
    logging.getLogger("finn_gewinnt").setLevel(logging.ERROR)
    # Zuerst: fehlt Chromium, soll das gleich auffallen
    with _browser(job["name"], bool(job["display"])) as browser:
        live_js = _served_live_js()
        quiet = _time_quiet(job["cases"])
        recognized, results = _recognize(job["cases"])
        display, shown = [], {}
        for case, delay in job["display"]:
            seconds, shown[case["name"]] = _time_display(browser, case, delay)
            if seconds is not None:
                display.append(seconds)
    report = {
        "package": finn_gewinnt.__file__,
        "live_js": live_js,
        "quiet": quiet,
        "recognize": recognized,
        "display": display,
        "results": results,
        "shown": shown,
    }
    Path(job["out"]).write_text(json.dumps(report), encoding="utf-8")


# Vergleich


def check_origin(name: str, checkout: Path, report: dict) -> tuple[str, str]:
    """Gemessener Code und live.js stammen aus dem Checkout des Stands.

    Gibt den Pfad des Pakets im Checkout und den Abfragetakt zurück.
    """
    package = Path(report["package"]).resolve()
    source = checkout.resolve() / "src"
    if not package.is_relative_to(source):
        raise UsageError(
            f"Stand '{name}': finn_gewinnt kommt nicht aus seinem Checkout, sondern aus"
            f" {package.parent.name}."
        )
    local = package.parent / "web" / "static" / "live.js"
    if report["live_js"].splitlines() != local.read_text(encoding="utf-8").splitlines():
        raise UsageError(f"Stand '{name}': das ausgelieferte live.js ist nicht das des Checkouts.")
    poll = next((s for s in report["live_js"].splitlines() if "POLL_MS =" in s), "POLL_MS unklar")
    return package.relative_to(checkout.resolve()).as_posix(), poll.strip(" ;").removeprefix(
        "const "
    )


def _commit(checkout: Path) -> str:
    command = ["git", "-C", str(checkout), "describe", "--always", "--dirty=+Änderungen"]
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    except OSError:
        return "Commit unbekannt"
    return done.stdout.strip() if done.returncode == 0 else "Commit unbekannt"


def _run(name: str, checkout: Path, job: dict) -> dict:
    """Ein Lauf eines Stands, mit `uv run` in dessen eigener Umgebung."""
    inherited = ("VIRTUAL_ENV", "PYTHONPATH", "UV_PROJECT", "UV_PROJECT_ENVIRONMENT")
    env = {key: value for key, value in os.environ.items() if key not in inherited}
    with tempfile.TemporaryDirectory() as folder:
        job_file, out = Path(folder) / "job.json", Path(folder) / "report.json"
        job_file.write_text(json.dumps(job | {"name": name, "out": str(out)}), encoding="utf-8")
        command = [os.environ.get("UV", "uv"), "run", "--quiet", "--frozen"]
        command += ["--project", str(checkout), "python", str(Path(__file__).resolve())]
        code = subprocess.run([*command, "--worker", str(job_file)], cwd=checkout, env=env)
        if code.returncode == EXIT_NO_BROWSER:
            sys.exit(EXIT_NO_BROWSER)
        if code.returncode or not out.exists():
            raise UsageError(f"Messung des Stands '{name}' fehlgeschlagen, Meldung oben.")
        return json.loads(out.read_text(encoding="utf-8"))


def find_differences(reports: dict[str, list[dict]]) -> list[str]:
    """Jeder Lauf gegen den ersten Lauf des ersten Stands."""
    first_name, (first, *_) = next(iter(reports.items()))
    found = {}
    for name, runs in reports.items():
        for run, report in enumerate(runs):
            for case, result in report["results"].items():
                expected = first["results"][case]
                if result != expected:
                    found.setdefault(
                        f"{case}: {first_name} {' '.join(expected)}, {name} {' '.join(result)}"
                    )
            # Je Lauf andere Würfe, daher mit demselben Lauf des ersten Stands vergleichen
            for case, field in report["shown"].items():
                expected = reports[first_name][run]["shown"][case]
                if field != expected:
                    found.setdefault(f"{case} im Browser: {first_name} {expected}, {name} {field}")
    return list(found)


def format_table(reports: dict[str, list[dict]]) -> str:
    rows = (
        ("Scene.update in Ruhe", "quiet"),
        ("recognize je Dart", "recognize"),
        ("Anzeige im Browser", "display"),
    )
    names = list(reports)
    heads = [*names, "Differenz"] if len(names) > 1 else names
    lines = [f"{'Zeit in ms':<30}" + "".join(f"{h:>11}" for h in heads)]
    for title, key in rows:
        values = [[1000 * s for report in reports[n] for s in report[key]] for n in names]
        if not all(values):
            continue
        for label, figure in (("Median", statistics.median), ("max.", max)):
            figures = [figure(v) for v in values]
            cells = [f"{x:.1f}" for x in figures]
            if len(names) > 1:
                cells.append(f"{figures[1] - figures[0]:+.1f}")
            lines.append(f"{title:<22}{label:<8}" + "".join(f"{c:>11}" for c in cells))
            title = ""
    return "\n".join(lines)


def compare(args: argparse.Namespace) -> int:
    checkouts = {AFTER: ROOT}
    if args.before:
        checkouts = {BEFORE: args.before.resolve(), AFTER: ROOT}
        if not (checkouts[BEFORE] / "src" / "finn_gewinnt").is_dir():
            raise UsageError(f"--before: {args.before.name} ist kein Checkout von finn-gewinnt.")
    cases, candidates = collect_cases(args.only, args.turns)
    chosen = [] if args.no_browser else candidates[: args.throws]
    delays = random.Random(0)
    display = [(case, SETTLE_S + delays.uniform(0, POLL_SPREAD_S)) for case in chosen]
    print(
        f"{len(cases)} Würfe, je Stand {args.runs} Läufe, Anzeige mit {len(display)} Würfen",
        flush=True,
    )
    reports = {name: [] for name in checkouts}
    for run in range(args.runs):
        # Wechselnd beginnen, damit Last und Temperatur beide gleich treffen
        order = list(checkouts)[:: -1 if run % 2 else 1]
        for name in order:
            print(f"Lauf {run + 1}/{args.runs}: {name}", flush=True)
            job = {"cases": cases, "display": display[run :: args.runs]}
            reports[name].append(_run(name, checkouts[name], job))
    print()
    for name, checkout in checkouts.items():
        for report in reports[name]:
            package, poll = check_origin(name, checkout, report)
        print(f"{name}: {_commit(checkout)}, finn_gewinnt aus {package}, live.js {poll}")
    print(f"\n{format_table(reports)}\n")
    missing = sorted(
        {
            f"{case} ({name})"
            for name, runs in reports.items()
            for report in runs
            for case, field in report["shown"].items()
            if field == "nicht angezeigt"
        }
    )
    if missing:
        print("Nicht angezeigt, daher ohne Zeit: " + ", ".join(missing))
    differences = find_differences(reports)
    if differences:
        print(f"{len(differences)} Abweichungen (Feld, Status):")
        print("\n".join(f"  {d}" for d in differences))
        return EXIT_DIFFERENT
    print("Keine Abweichung in Feld und Status.")
    return 0


def _positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("mindestens 1")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Vergleicht Zeit und Ergebnisse dieses Checkouts mit einem anderen."
    )
    parser.add_argument("--before", type=Path, help="alter Checkout, ohne: nur dieser Stand")
    parser.add_argument(
        "--turns",
        type=Path,
        nargs="+",
        action="extend",
        default=[],
        help="zusätzlich diese Aufnahmen, z. B. data/turns",
    )
    parser.add_argument("--runs", type=_positive, default=RUNS, help="Läufe je Stand")
    parser.add_argument(
        "--throws", type=_positive, default=THROWS, help="Würfe je Stand für die Anzeige"
    )
    parser.add_argument(
        "--only",
        nargs="+",
        default=[],
        help="nur diese Ordner aus tests/fixtures, Muster wie dart-0*",
    )
    parser.add_argument("--no-browser", action="store_true", help="nur die Rechenzeit messen")
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    sys.stdout.reconfigure(errors="replace")
    if args.worker:
        work(args.worker)
        return 0
    try:
        return compare(args)
    except UsageError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return EXIT_FAILED
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
