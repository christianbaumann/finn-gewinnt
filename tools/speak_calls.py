# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = [
#     "kokoro==0.9.4",
#     "numpy>=2,<3",
#     "torch>=2.5,<2.9",
#     "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
# ]
# ///
"""Spricht die Sprechliste mit der Stimme bm_george (Kokoro-82M) als Aufnahme ein.

Anleitung: docs/ansagen.md
"""

import argparse
import os
import sys
import wave
from collections.abc import Callable
from pathlib import Path

import cut_calls
import numpy as np

SOURCES = cut_calls.ROOT / "data" / "ansagen"
MODEL = "hexgrad/Kokoro-82M"
VOICE = "bm_george"
BRITISH_ENGLISH = "b"
MODEL_CACHE = cut_calls.ROOT / "data" / "kokoro"
SAMPLE_RATE = 24000  # feste Rate des Modells
GAP_SECONDS = 1.0

Speak = Callable[[str], np.ndarray]


def kokoro() -> Speak:
    # Muss vor dem Import stehen, die Bibliothek liest die Variable beim Laden
    os.environ.setdefault("HF_HOME", str(MODEL_CACHE))
    from kokoro import KPipeline

    pipeline = KPipeline(lang_code=BRITISH_ENGLISH, repo_id=MODEL)

    def speak(text: str) -> np.ndarray:
        chunks = pipeline(text if text.endswith("!") else f"{text}.", voice=VOICE)
        return np.concatenate([np.asarray(chunk.audio) for chunk in chunks])

    return speak


def write(path: Path, calls: tuple[cut_calls.Call, ...], speak: Speak) -> None:
    """Alle Ansagen mit Pausen dazwischen in eine WAV-Datei."""
    gap = np.zeros(round(GAP_SECONDS * SAMPLE_RATE))
    samples = np.concatenate([part for call in calls for part in (speak(call.text), gap)])
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)
        file.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


def main(argv: list[str] | None = None, speak: Speak | None = None) -> int:
    parser = argparse.ArgumentParser(description="Spricht Ansagen künstlich ein.")
    parser.add_argument(
        "sections",
        nargs="*",
        metavar="VON[..BIS]",
        help="Abschnitt der Sprechliste, ohne Angabe die ganze Liste",
    )
    parser.add_argument("--out", type=Path, default=SOURCES, help="Ordner für die Aufnahmen")
    args = parser.parse_args(argv)
    try:
        jobs = [
            (section, cut_calls.parse_spec(f"={section}" if section else "")[1])
            for section in args.sections or [""]
        ]
    except cut_calls.CutError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    speak = speak or kokoro()
    args.out.mkdir(parents=True, exist_ok=True)
    for section, calls in jobs:
        path = args.out / f"ki-{section or 'alle'}.wav"
        write(path, calls, speak)
        spec = f"{path}={section}" if section else str(path)
        print(f"Schneiden mit: uv run python tools/cut_calls.py {spec}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
