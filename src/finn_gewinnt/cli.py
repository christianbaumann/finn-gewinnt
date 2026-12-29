import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import cv2

from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.replay import META_FILE
from finn_gewinnt.cameras.source import CameraError, FrameSet, RecordingError
from finn_gewinnt.measure import CameraStats, summarize

DEFAULT_SECONDS = 30.0
MIN_FPS = 25.0
# Längere Lücken gelten als Abbruch
MAX_GAP_MS = 1000.0
DATA_DIR = Path("data")


def save_frames(frames: FrameSet, folder: Path, label: str) -> None:
    try:
        folder.mkdir(parents=True, exist_ok=True)
        meta_path = folder / META_FILE
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        cameras = meta.setdefault("cameras", {})
        for frame in frames.frames:
            path = folder / f"{frame.camera}-{label}.png"
            if not cv2.imwrite(str(path), frame.image):
                raise RecordingError(f"{path} lässt sich nicht schreiben.")
            height, width = frame.image.shape[:2]
            cameras[frame.camera] = {"crop_offset": [0, 0], "original_size": [width, height]}
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    except (OSError, ValueError) as error:
        raise RecordingError(f"Speichern nach {folder} fehlgeschlagen: {error}") from error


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


def _open(args: argparse.Namespace) -> live.LiveCameras:
    return live.LiveCameras(live.select_cameras(live.list_cameras(), args.cameras))


def _cameras(args: argparse.Namespace) -> int:
    for camera in live.list_cameras():
        kind = "USB " if camera.is_usb else "    "
        print(f"{camera.index:2}  {kind} {camera.name}  [{camera.unique_id}]")
    return 0


def _measure(args: argparse.Namespace) -> int:
    with _open(args) as cameras:
        start, records = cameras.record(args.seconds)
    stats = summarize(records, start, args.seconds, live.FRAME_RATE)
    print(format_stats(stats))
    unstable = [s.camera for s in stats if s.fps < MIN_FPS or s.longest_gap_ms > MAX_GAP_MS]
    if unstable:
        print(f"Unter {MIN_FPS:.0f} fps oder abgebrochen: {', '.join(unstable)}")
    return 1 if unstable else 0


def _snapshot(args: argparse.Namespace) -> int:
    folder = args.out or DATA_DIR / datetime.now().strftime("%Y%m%d-%H%M%S")
    with _open(args) as cameras:
        save_frames(cameras.read(), folder, args.label)
    print(folder)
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
        "--cameras", type=int, nargs=live.CAMERA_COUNT, metavar="INDEX", help="statt USB-Kameras"
    )

    measure = commands.add_parser("measure", parents=[selection], help="Bildrate messen")
    measure.add_argument("--seconds", type=_positive, default=DEFAULT_SECONDS)
    measure.set_defaults(run=_measure)

    snapshot = commands.add_parser("snapshot", parents=[selection], help="Bildsatz speichern")
    snapshot.add_argument("--label", default="empty", help="z. B. empty oder darts")
    snapshot.add_argument("--out", type=Path, help="Zielordner, Standard data/<Zeit>")
    snapshot.set_defaults(run=_snapshot)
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
