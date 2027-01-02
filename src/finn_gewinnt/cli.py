import argparse
import sys
from datetime import datetime
from functools import partial
from pathlib import Path

import cv2

from finn_gewinnt import accuracy, storage
from finn_gewinnt.app_info import app_info
from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import (
    CAMERA_COUNT,
    CameraAccessError,
    CameraError,
    CameraMissingError,
    CameraReadError,
    RecordingError,
    Renamed,
)
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.domain.turn import Confidence
from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.image_file import write_image
from finn_gewinnt.measure import CameraStats, summarize
from finn_gewinnt.vision.calibration import match_cameras
from finn_gewinnt.vision.locate import Hit
from finn_gewinnt.vision.scene import recognize
from finn_gewinnt.web.mode_app import Switch

DEFAULT_SECONDS = 30.0
MIN_FPS = 25.0
# Längere Lücken gelten als Abbruch
MAX_GAP_MS = 1000.0
DATA_DIR = Path("data")
DEFAULT_PORT = 8000
AXIS_COLOR = (0, 255, 0)


def _format_skew(skew_ms: float | None) -> str:
    return "-" if skew_ms is None else f"{skew_ms:.1f} ms"


def format_stats(stats: list[CameraStats]) -> str:
    lines = ["Kamera   fps  Aussetzer  max. Lücke  Lesefehler  Versatz zu cam1"]
    lines += [
        f"{s.camera:<6} {s.fps:5.1f}  {s.dropouts:9}  {s.longest_gap_ms:7.1f} ms"
        f"  {s.failures:10}  {_format_skew(s.skew_ms):>15}"
        for s in stats
    ]
    return "\n".join(lines)


def _select(args: argparse.Namespace) -> list[live.CameraInfo]:
    return live.select_cameras(live.list_cameras(), args.cameras)


def _open(cameras: list[live.CameraInfo]) -> live.LiveCameras:
    return live.LiveCameras([c.index for c in cameras])


def _cameras(args: argparse.Namespace) -> int:
    for camera in sorted(live.list_cameras(), key=lambda c: c.unique_id):
        kind = "USB " if camera.is_usb else "    "
        print(f"{camera.unique_id:<38}  {kind} {camera.name}")
    return 0


def _measure(args: argparse.Namespace) -> int:
    with _open(_select(args)) as cameras:
        start, records = cameras.record(args.seconds)
    stats = summarize(records, start, args.seconds, live.FRAME_RATE)
    print(format_stats(stats))
    unstable = [s.camera for s in stats if s.fps < MIN_FPS or s.longest_gap_ms > MAX_GAP_MS]
    if unstable:
        print(f"Unter {MIN_FPS:.0f} fps oder abgebrochen: {', '.join(unstable)}")
    return 1 if unstable else 0


def _snapshot(args: argparse.Namespace) -> int:
    folder = args.out or DATA_DIR / datetime.now().strftime("%Y%m%d-%H%M%S")
    selected = _select(args)
    ids = {f"cam{n}": c.unique_id for n, c in enumerate(selected, start=1)}
    with _open(selected) as cameras:
        storage.save_frames(cameras.read(), folder, args.label, ids)
    print(folder)
    return 0


def _format_hit(hit: Hit | None) -> str:
    if hit is None:
        return f"{Confidence.UNCLEAR.value}: keine Punkte, Eingabe von Hand"
    score = score_at(hit.point)
    return (
        f"Feld {score.label}, {score.points} Punkte, {hit.confidence.value} ({hit.cameras} Kameras)"
    )


def _detect(args: argparse.Namespace) -> int:
    calibrations = storage.load_calibrations(args.calibration or args.folder)
    before = {f.camera: f.image for f in ReplaySource(args.folder, args.before).read().frames}
    after = {f.camera: f.image for f in ReplaySource(args.folder, args.after).read().frames}
    for name in after:
        if name not in calibrations:
            raise RecordingError(f"Keine Kalibrierung für {name}.")
    found = recognize(before, after, None, {n: c for n, (_, c) in calibrations.items()}, after)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, frame in after.items():
        axis = found.axes.get(name)
        image = frame.copy()
        if axis:
            tail, tip = (tuple(map(round, point)) for point in axis)
            cv2.line(image, tail, tip, AXIS_COLOR, 2)
        else:
            print(f"{name}: keine Dartachse")
        write_image(args.out / f"{name}-axis.png", image)
    print(_format_hit(found.hit))
    print(f"Kontrollbilder: {args.out}")
    return 0


def _evaluate(args: argparse.Namespace) -> int:
    evaluation = accuracy.evaluate(args.turns)
    print(accuracy.format_report(evaluation))
    return 0 if evaluation.share >= accuracy.TARGET_SHARE else 1


def _web(args: argparse.Namespace) -> int:
    from finn_gewinnt.web.server import serve

    serve(args.port, args.data, args.replay)
    return 0


def _live_cameras(saved_ids: list[str]) -> list[live.CameraInfo]:
    """Die Kameras der Kalibrierung, nach dem Umstecken die USB-Kameras."""
    found = live.list_cameras()
    try:
        return live.select_cameras(found, saved_ids)
    except CameraMissingError:
        return live.select_cameras(found)


def _live(args: argparse.Namespace) -> int:
    _play(args)
    return 0


def _play(args: argparse.Namespace, switching: bool = False) -> Switch | None:
    """Spielseite mit Kameras, mit `switching` bis zum Schalter."""
    from finn_gewinnt.web.server import choose_cameras, serve_live

    app_info()  # Codestand beim Start festhalten, nicht erst beim ersten Speichern
    saved = storage.load_calibrations(args.data)
    calibrations = {name: c for name, (_, c) in saved.items()}
    references = storage.load_references(args.data)
    selected = _live_cameras([saved[name][0] for name in sorted(saved)])
    with _open(selected) as cameras:
        # Die Quelle zählt cam1 ff. nach `selected`, die Zuordnung folgt aus den Bildern
        ids = {f"cam{n}": c.unique_id for n, c in enumerate(selected, start=1)}
        images = {f.camera: f.image for f in cameras.read().frames}
        assignment = match_cameras(references, calibrations, images) or choose_cameras(
            args.port, references, images
        )
        camera_ids = {name: ids[key] for name, key in assignment.items()}
        storage.save_camera_ids(args.data, camera_ids)
        source = Renamed(cameras, {key: name for name, key in assignment.items()})
        store = GameStorage(DATA_DIR)
        return serve_live(
            args.port,
            source,
            calibrations,
            references,
            args.data,
            args.turns,
            store,
            camera_ids,
            switching,
        )


def _calibration_problem(folder: Path) -> str | None:
    """Warum `start` erst kalibrieren muss, None wenn die Kalibrierung vollständig ist."""
    try:
        saved = storage.load_calibrations(folder)
        storage.load_references(folder)
    except RecordingError as error:
        return str(error)
    if any(f"cam{n}" not in saved for n in range(1, CAMERA_COUNT + 1)):
        return f"Kalibrierung in {folder} unvollständig."
    return None


def _saved_ids(folder: Path) -> list[str]:
    """Die Kameras der Kalibrierung, leer ohne lesbare."""
    try:
        saved = storage.load_calibrations(folder)
    except RecordingError:
        return []
    return [saved[name][0] for name in sorted(saved)]


def _search_cameras(folder: Path) -> None:
    """Öffnet die Kameras probeweise, sonst CameraError."""
    with _open(_live_cameras(_saved_ids(folder))):
        pass


def _camera_step(args: argparse.Namespace) -> Switch | None:
    """Ein Schritt mit Kameras: Meldung, Erstkalibrierung oder Spielseite."""
    from finn_gewinnt.web.server import calibrate_first, report_no_cameras

    try:
        _live_cameras(_saved_ids(args.data))
        if problem := _calibration_problem(args.data):
            print(problem)
            return calibrate_first(args.port, args.data) or Switch.CAMERA
        return _play(args, switching=True)
    except (CameraMissingError, CameraAccessError, CameraReadError) as error:
        print(error)
        return report_no_cameras(args.port, str(error), partial(_search_cameras, args.data))


def _start(args: argparse.Namespace) -> int:
    from finn_gewinnt.web.server import serve_simulation

    step = Switch.SIMULATION if args.simulate else Switch.CAMERA
    while step:
        if step is Switch.SIMULATION:
            # Eigene Ablage: Testspiele laufen nie im Kamerabetrieb weiter
            store = GameStorage(DATA_DIR / "simulation")
            step = serve_simulation(args.port, args.turns, store)
        else:
            step = _camera_step(args)
    return 0


def _positive(text: str) -> float:
    value = float(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("muss größer als 0 sein")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="finn-gewinnt")
    commands = parser.add_subparsers(required=True)

    listing = commands.add_parser("cameras", help="Kameras auflisten")
    listing.set_defaults(run=_cameras)

    selection = argparse.ArgumentParser(add_help=False)
    selection.add_argument(
        "--cameras", nargs=live.CAMERA_COUNT, metavar="ID", help="unique IDs statt USB-Kameras"
    )

    measure = commands.add_parser("measure", parents=[selection], help="Bildrate messen")
    measure.add_argument("--seconds", type=_positive, default=DEFAULT_SECONDS)
    measure.set_defaults(run=_measure)

    snapshot = commands.add_parser("snapshot", parents=[selection], help="Bildsatz speichern")
    snapshot.add_argument("--label", default="empty", help="z. B. empty oder darts")
    snapshot.add_argument("--out", type=Path, help="Zielordner, Standard data/<Zeit>")
    snapshot.set_defaults(run=_snapshot)

    detect = commands.add_parser("detect", help="Neuen Dart in einem Bildpaar erkennen")
    detect.add_argument("folder", type=Path, help="Ordner mit Bildern und meta.json")
    detect.add_argument("--before", default="empty", help="Label vor dem Einstich")
    detect.add_argument("--after", default="darts", help="Label nach dem Einstich")
    detect.add_argument("--calibration", type=Path, help="Standard: meta.json im Ordner")
    detect.add_argument("--out", type=Path, default=DATA_DIR / "detect", help="Kontrollbilder")
    detect.set_defaults(run=_detect)

    evaluate = commands.add_parser("evaluate", help="Genauigkeit an geprüften Aufnahmen messen")
    evaluate.add_argument("--turns", type=Path, default=DATA_DIR / "turns", help="Aufnahmen")
    evaluate.set_defaults(run=_evaluate)

    playing = argparse.ArgumentParser(add_help=False)
    playing.add_argument("--port", type=int, default=DEFAULT_PORT)
    playing.add_argument("--data", type=Path, default=DATA_DIR / "calibration", help="Kalibrierung")
    playing.add_argument("--turns", type=Path, default=DATA_DIR / "turns", help="Aufnahmen")

    start = commands.add_parser("start", parents=[playing], help="Kalibrieren und spielen")
    start.add_argument("--simulate", action="store_true", help="ohne Kameras, Klick zählt")
    start.set_defaults(run=_start)

    web = commands.add_parser("web", help="Kalibrierung im Browser")
    web.add_argument("--port", type=int, default=DEFAULT_PORT)
    web.add_argument("--data", type=Path, default=DATA_DIR / "calibration", help="Ablage")
    web.add_argument("--replay", type=Path, help="gespeicherte Bilder statt Kameras")
    web.set_defaults(run=_web)

    viewer = commands.add_parser(
        "live", parents=[playing], help="Aufnahme live im Browser anzeigen"
    )
    viewer.set_defaults(run=_live)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.run(args)
    except CameraError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
