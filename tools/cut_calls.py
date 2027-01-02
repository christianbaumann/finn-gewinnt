"""Schneidet lange Sprachaufnahmen an den Pausen zu den Ansage-Dateien.

Anleitung: docs/ansagen.md
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "src" / "finn_gewinnt" / "web" / "static" / "ansagen"

# Mit 3 Darts nicht zu werfen
IMPOSSIBLE_SCORES = {163, 166, 169, 172, 173, 175, 176, 178, 179}
SAMPLE_RATE = 44100
NOISE_DB = -40.0  # leiser gilt als Stille
PAUSE_SECONDS = 0.5  # kürzere Lücken gehören zur Ansage, etwa in "You require"
MIN_CALL_SECONDS = 0.15  # kürzer ist ein Knacken
SILENCE_STEP_SECONDS = 0.05  # kleinste Stille, die am Rand entfernt wird
MARGIN_SECONDS = 0.05  # bleibt am Rand stehen, damit kein Anlaut fehlt
TARGET_RMS_DB = -20.0
PEAK_LIMIT_DB = -1.0


@dataclass(frozen=True)
class Call:
    name: str  # Dateiname ohne .mp3
    text: str  # so wird es gesprochen


CALLS = (
    Call("no_score", "No score!"),
    *(Call(str(n), str(n)) for n in range(1, 181) if n not in IMPOSSIBLE_SCORES),
    Call("game-on", "Game On"),
    Call("game-shot", "Game Shot"),
    Call("match", "Game Shot and the Match"),
    Call("du-brauchst", "You require"),
    *(
        Call(f"camera-{number}-{state}", f"Camera {word} is {state}")
        for state in ("black", "back")
        for number, word in enumerate(("one", "two", "three"), start=1)
    ),
    Call("no-marks", "No marks"),
    Call("marks-1", "One mark"),
    *(
        Call(f"marks-{number}", f"{word} marks")
        for number, word in enumerate(
            ("Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"), start=2
        )
    ),
    *(Call(text.lower(), text) for text in ("Double", "Triple", "Inner", "Outer", "Bull")),
)


class CutError(Exception):
    pass


def parse_spec(spec: str) -> tuple[Path, tuple[Call, ...]]:
    """`DATEI`, `DATEI=NAME` oder `DATEI=VON..BIS`."""
    path, separator, section = spec.rpartition("=")
    if not separator:
        return Path(spec), CALLS
    first, _, last = section.partition("..")
    names = [call.name for call in CALLS]
    for name in (first, last or first):
        if name not in names:
            raise CutError(f"Unbekannte Ansage {name!r}. Alle Namen: --list")
    calls = CALLS[names.index(first) : names.index(last or first) + 1]
    if not calls:
        raise CutError(f"{section!r}: {last} steht in der Liste vor {first}.")
    return Path(path), calls


def _ffmpeg(source: Path, *arguments: str) -> str:
    """Führt ffmpeg aus und liefert dessen Meldungen."""
    result = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-y", *arguments],
        capture_output=True,
        text=True,
        errors="replace",
    )
    if result.returncode:
        detail = (result.stderr.strip().splitlines() or ["ohne Meldung"])[-1]
        raise CutError(f"{source}: ffmpeg scheitert: {detail}")
    return result.stderr


def _read(wav: Path) -> np.ndarray:
    with wave.open(str(wav), "rb") as file:
        return np.frombuffer(file.readframes(file.getnframes()), "<i2") / 32768


def _pieces(
    source: Path, wav: Path, duration: float, noise: float, pause: float
) -> list[tuple[float, float]]:
    """Anfang und Ende je Ansage in Sekunden."""
    log = _ffmpeg(
        source,
        "-i",
        str(wav),
        "-af",
        f"silencedetect=noise={noise}dB:d={SILENCE_STEP_SECONDS}",
        "-f",
        "null",
        "-",
    )
    starts = [float(s) for s in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(s) for s in re.findall(r"silence_end: (-?[\d.]+)", log)]
    pieces: list[tuple[float, float]] = []
    loud_from = 0.0
    for start, end in [*zip_longest(starts, ends, fillvalue=duration), (duration, duration)]:
        if start > loud_from:
            if pieces and loud_from - pieces[-1][1] < pause:
                pieces[-1] = (pieces[-1][0], start)
            else:
                pieces.append((loud_from, start))
        loud_from = end
    return [(start, end) for start, end in pieces if end - start >= MIN_CALL_SECONDS]


def _gain(samples: np.ndarray) -> float:
    """Verstärkung in dB auf gleiche mittlere Lautstärke, ohne zu übersteuern."""
    rms = 20 * np.log10(np.sqrt(np.mean(samples**2)))
    peak = 20 * np.log10(np.max(np.abs(samples)))
    return float(min(TARGET_RMS_DB - rms, PEAK_LIMIT_DB - peak))


def cut(source: Path, calls: tuple[Call, ...], folder: Path, noise: float, pause: float) -> None:
    """Legt je Ansage eine MP3 in `folder` ab."""
    wav = folder / "aufnahme.wav"
    _ffmpeg(source, "-i", str(source), "-vn", "-ac", "1", "-ar", str(SAMPLE_RATE), str(wav))
    samples = _read(wav)
    duration = len(samples) / SAMPLE_RATE
    pieces = _pieces(source, wav, duration, noise, pause)
    if len(pieces) != len(calls):
        section = f"{calls[0].text} bis {calls[-1].text}" if len(calls) > 1 else calls[0].text
        raise CutError(
            f"{source}: Soll {len(calls)} Stücke ({section}), Ist {len(pieces)}. "
            "Nichts geschrieben. Aufnahme prüfen oder --pause und --noise anpassen."
        )
    for call, (start, end) in zip(calls, pieces, strict=True):
        gain = _gain(samples[round(start * SAMPLE_RATE) : round(end * SAMPLE_RATE)])
        trim = f"atrim=start={max(start - MARGIN_SECONDS, 0)}:end={end + MARGIN_SECONDS}"
        _ffmpeg(
            source,
            "-i",
            str(wav),
            "-af",
            f"{trim},asetpts=PTS-STARTPTS,volume={gain}dB",
            "-codec:a",
            "libmp3lame",
            "-q:a",
            "4",
            str(folder / f"{call.name}.mp3"),
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Schneidet Sprachaufnahmen zu Ansagen.")
    parser.add_argument(
        "recordings",
        nargs="*",
        metavar="DATEI[=VON[..BIS]]",
        help="Aufnahme und ihr Abschnitt der Sprechliste, ohne Angabe die ganze Liste",
    )
    parser.add_argument("--list", action="store_true", help="Sprechliste ausgeben")
    parser.add_argument("--out", type=Path, default=TARGET, help="Zielordner")
    parser.add_argument("--noise", type=float, default=NOISE_DB, help="Stille unter dB")
    parser.add_argument(
        "--pause", type=float, default=PAUSE_SECONDS, help="Pause zwischen Ansagen in s"
    )
    args = parser.parse_args(argv)
    if args.list:
        for number, call in enumerate(CALLS, start=1):
            print(f"{number:3}  {call.text}")
        return 0
    if not args.recordings:
        parser.error("Keine Aufnahme angegeben.")
    try:
        jobs = [parse_spec(spec) for spec in args.recordings]
        if not shutil.which("ffmpeg"):
            raise CutError(
                "ffmpeg fehlt. macOS: brew install ffmpeg, Windows: winget install ffmpeg"
            )
        # Erst alles schneiden, damit ein Fehler vorhandene Dateien nicht antastet
        with tempfile.TemporaryDirectory() as temp:
            for source, calls in jobs:
                cut(source, calls, Path(temp), args.noise, args.pause)
            args.out.mkdir(parents=True, exist_ok=True)
            written = sorted(Path(temp).glob("*.mp3"))
            for file in written:
                shutil.move(file, args.out / file.name)
    except CutError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    print(f"{len(written)} Ansagen in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
