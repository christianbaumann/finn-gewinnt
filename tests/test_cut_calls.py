import importlib.util
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

_spec = importlib.util.spec_from_file_location(
    "cut_calls", Path(__file__).parents[1] / "tools" / "cut_calls.py"
)
cut_calls = importlib.util.module_from_spec(_spec)
sys.modules["cut_calls"] = cut_calls
_spec.loader.exec_module(cut_calls)

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg fehlt")

RATE = 44100
TONE, PAUSE = 0.4, 1.0


def silence(seconds):
    return np.zeros(round(seconds * RATE))


def tone(frequency, seconds=TONE, amplitude=0.3):
    return amplitude * np.sin(2 * np.pi * frequency * np.arange(round(seconds * RATE)) / RATE)


def write_wav(path, parts):
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((np.concatenate(parts) * 32767).astype("<i2").tobytes())
    return path


def recording(path, frequencies):
    parts = [silence(0.3)]
    for frequency in frequencies:
        parts += [tone(frequency), silence(PAUSE)]
    return write_wav(path, parts)


def samples(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
        check=True,
        capture_output=True,
    ).stdout
    return np.frombuffer(raw, "<i2") / 32768


def pitch(path):
    spectrum = np.abs(np.fft.rfft(data := samples(path)))
    return round(np.argmax(spectrum) * RATE / len(data), -2)


def names(folder):
    return sorted(p.name for p in folder.glob("*"))


@pytest.fixture
def out(tmp_path):
    folder = tmp_path / "ansagen"
    folder.mkdir()
    return folder


def cut(out, *specs):
    return cut_calls.main([*map(str, specs), "--out", str(out)])


def test_list_has_all_reachable_scores_and_then_the_words():
    impossible = {163, 166, 169, 172, 173, 175, 176, 178, 179}
    numbers = [str(n) for n in range(1, 181) if n not in impossible]

    assert [call.name for call in cut_calls.CALLS] == [
        "no_score",
        *numbers,
        "game-on",
        "game-shot",
        "match",
        "du-brauchst",
        "camera-1-black",
        "camera-2-black",
        "camera-3-black",
        "camera-1-back",
        "camera-2-back",
        "camera-3-back",
        "no-marks",
        *(f"marks-{n}" for n in range(1, 10)),
        "double",
        "triple",
        "inner",
        "outer",
        "bull",
    ]
    assert len(numbers) == 171


def test_prints_the_list_in_speaking_order(capsys):
    assert cut_calls.main(["--list"]) == 0

    lines = capsys.readouterr().out.splitlines()
    assert [line.split(maxsplit=1)[1] for line in lines[-26:]] == [
        "180",
        "Game On",
        "Game Shot",
        "Game Shot and the Match",
        "You require",
        "Camera one is black",
        "Camera two is black",
        "Camera three is black",
        "Camera one is back",
        "Camera two is back",
        "Camera three is back",
        "No marks",
        "One mark",
        "Two marks",
        "Three marks",
        "Four marks",
        "Five marks",
        "Six marks",
        "Seven marks",
        "Eight marks",
        "Nine marks",
        "Double",
        "Triple",
        "Inner",
        "Outer",
        "Bull",
    ]
    assert len(lines) == len(cut_calls.CALLS)


@needs_ffmpeg
def test_names_pieces_in_list_order(tmp_path, out):
    source = recording(tmp_path / "a.wav", [500, 900, 1300])

    assert cut(out, f"{source}=179..game-on") == 1
    assert cut(out, f"{source}=180..game-shot") == 0

    assert names(out) == ["180.mp3", "game-on.mp3", "game-shot.mp3"]
    assert [pitch(out / f"{n}.mp3") for n in ("180", "game-on", "game-shot")] == [500, 900, 1300]


@needs_ffmpeg
def test_processes_several_recordings_and_replaces_a_single_call(tmp_path, out):
    first = recording(tmp_path / "a.wav", [500, 900])
    second = recording(tmp_path / "b.wav", [1300, 1700])
    again = recording(tmp_path / "c.wav", [2100])

    assert cut(out, f"{first}=no_score..1", f"{second}=2..3") == 0
    assert cut(out, f"{again}=2") == 0

    assert names(out) == ["1.mp3", "2.mp3", "3.mp3", "no_score.mp3"]
    assert [pitch(out / f"{n}.mp3") for n in ("no_score", 1, 2, 3)] == [500, 900, 2100, 1700]


@needs_ffmpeg
def test_trims_silence_and_levels_loudness(tmp_path, out):
    source = write_wav(
        tmp_path / "a.wav",
        [silence(2), tone(500, amplitude=0.05), silence(PAUSE), tone(900, amplitude=0.8)],
    )

    assert cut(out, f"{source}=no_score..1") == 0

    quiet, loud = samples(out / "no_score.mp3"), samples(out / "1.mp3")
    for piece in (quiet, loud):
        assert TONE <= len(piece) / RATE < TONE + 0.25
    rms = [np.sqrt(np.mean(piece**2)) for piece in (quiet, loud)]
    assert rms[0] == pytest.approx(rms[1], rel=0.15)


@needs_ffmpeg
def test_keeps_short_gaps_within_a_call_and_ignores_clicks(tmp_path, out):
    source = write_wav(
        tmp_path / "a.wav",
        [tone(500), silence(0.2), tone(500), silence(PAUSE), tone(900, 0.03), silence(PAUSE)],
    )

    assert cut(out, f"{source}=match") == 0

    assert len(samples(out / "match.mp3")) / RATE > 2 * TONE


@needs_ffmpeg
@pytest.mark.parametrize("pieces", [1, 3])
def test_wrong_number_of_pieces_overwrites_nothing(tmp_path, out, capsys, pieces):
    good = recording(tmp_path / "a.wav", [500])
    bad = recording(tmp_path / "b.wav", [900] * pieces)
    (out / "no_score.mp3").write_bytes(b"alt")

    assert cut(out, f"{good}=no_score", f"{bad}=1..2") == 1

    error = capsys.readouterr().err
    assert "b.wav" in error
    assert f"Soll 2 Stücke (1 bis 2), Ist {pieces}" in error
    assert names(out) == ["no_score.mp3"]
    assert (out / "no_score.mp3").read_bytes() == b"alt"


@needs_ffmpeg
def test_unreadable_recording_is_reported(tmp_path, out, capsys):
    assert cut(out, tmp_path / "fehlt.m4a") == 1

    assert "fehlt.m4a" in capsys.readouterr().err
    assert names(out) == []


@pytest.mark.parametrize("section", ["163", "5..1", "no_score..hallo"])
def test_unknown_section_is_reported(out, capsys, section):
    assert cut(out, f"a.wav={section}") == 1

    assert "Fehler:" in capsys.readouterr().err


def test_missing_ffmpeg_is_reported(monkeypatch, out, capsys):
    monkeypatch.setattr(cut_calls.shutil, "which", lambda name: None)

    assert cut(out, "a.m4a") == 1

    assert "ffmpeg fehlt" in capsys.readouterr().err


_speak_spec = importlib.util.spec_from_file_location(
    "speak_calls", Path(__file__).parents[1] / "tools" / "speak_calls.py"
)
speak_calls = importlib.util.module_from_spec(_speak_spec)
_speak_spec.loader.exec_module(speak_calls)


@pytest.fixture
def spoken():
    texts = []

    def speak(text):
        texts.append(text)
        return tone(500)

    speak.texts = texts
    return speak


@needs_ffmpeg
def test_spoken_recordings_can_be_cut(tmp_path, out, spoken):
    assert speak_calls.main(["180..game-on", "57", "--out", str(tmp_path)], spoken) == 0

    assert spoken.texts == ["180", "Game On", "57"]
    assert cut(out, f"{tmp_path / 'ki-180..game-on.wav'}=180..game-on") == 0
    assert cut(out, f"{tmp_path / 'ki-57.wav'}=57") == 0
    assert names(out) == ["180.mp3", "57.mp3", "game-on.mp3"]


def test_speaks_the_whole_list_by_default(tmp_path, spoken):
    assert speak_calls.main(["--out", str(tmp_path)], spoken) == 0

    assert spoken.texts == [call.text for call in cut_calls.CALLS]
    assert names(tmp_path) == ["ki-alle.wav"]


def test_unknown_call_is_not_spoken(tmp_path, spoken, capsys):
    assert speak_calls.main(["163", "--out", str(tmp_path)], spoken) == 1

    assert "Fehler:" in capsys.readouterr().err
    assert spoken.texts == []


def test_no_score_is_spoken_as_words(tmp_path, spoken):
    assert speak_calls.main(["no_score", "--out", str(tmp_path)], spoken) == 0

    assert spoken.texts == ["No score!"]


def test_delivered_calls_match_the_list():
    delivered = {p.name for p in cut_calls.TARGET.glob("*.mp3") if p.stat().st_size}

    assert delivered == {f"{call.name}.mp3" for call in cut_calls.CALLS}


@pytest.fixture
def model(monkeypatch):
    """Ersatz für Kokoro: je Wort 1 s mit der Nummer der Stelle, der Punkt 1 s Stille."""
    seeds = []

    class Pipeline:
        def __init__(self, **kwargs):
            pass

        def __call__(self, text, voice):
            words = [*text.rstrip(".!").split(), "."]
            tokens = [
                SimpleNamespace(text=word, start_ts=float(i), end_ts=float(i + 1))
                for i, word in enumerate(words)
            ]
            levels = [*range(1, len(words)), 0]
            audio = np.repeat(np.array(levels, float), speak_calls.SAMPLE_RATE)
            yield SimpleNamespace(audio=audio, tokens=tokens)

    monkeypatch.setitem(sys.modules, "kokoro", SimpleNamespace(KPipeline=Pipeline))
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(manual_seed=seeds.append))
    monkeypatch.setenv("HF_HOME", "unbenutzt")
    speak = speak_calls.kokoro()
    speak.seeds = seeds
    return speak


@pytest.mark.parametrize("number", ["4", "6", "8"])
def test_unclear_numbers_are_cut_from_their_sentence(model, number):
    word = len(speak_calls.SENTENCES[number].split())

    samples = model(number)

    # Nur das Wort: nichts vom Wort davor, von der Pause nach dem Punkt nur der Rand
    fade = round(speak_calls.FADE_SECONDS * speak_calls.SAMPLE_RATE)
    assert set(samples[fade:]) <= {0, word}
    assert samples[-1] == 0
    assert np.count_nonzero(samples) == speak_calls.SAMPLE_RATE - 1  # erstes Sample eingeblendet
    assert len(samples) < 1.2 * speak_calls.SAMPLE_RATE
    assert samples[0] == 0


def test_unclear_numbers_always_sound_the_same(model):
    model("6")
    model("Game On")

    assert model.seeds == [speak_calls.SEED]


def test_other_calls_are_spoken_whole(model):
    assert set(model("Game On")) == {0, 1, 2}
