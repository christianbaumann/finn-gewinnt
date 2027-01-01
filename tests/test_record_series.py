import json
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from finn_gewinnt import storage
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import CameraError, Frame, FrameSet
from tools import record_series

STEP_S = 0.1
# Versatz je Kamera, damit vertauschte Zeiten auffallen
SKEW_S = {"cam1": 0.0, "cam2": 0.007, "cam3": 0.013}


class FakeCameras:
    """Liefert ab `change_at` das zweite Bild und überschreibt je Kamera denselben Puffer."""

    def __init__(self, before, after, change_at=None):
        self.before, self.after, self.change_at = before, after, change_at
        self.buffers = {name: image.copy() for name, image in before.items()}
        self.delivered: list[FrameSet] = []

    def read(self) -> FrameSet:
        number = len(self.delivered)
        now = 100.0 + number * STEP_S
        moved = self.change_at is not None and number * STEP_S >= self.change_at - 1e-9
        frames = []
        for name, buffer in self.buffers.items():
            buffer[:] = (self.after if moved else self.before)[name]
            buffer[0, 0] = number % 256  # macht jedes Bild unterscheidbar
            frames.append(Frame(name, buffer, now + SKEW_S[name]))
        frame_set = FrameSet(tuple(frames))
        self.delivered.append(
            FrameSet(tuple(Frame(f.camera, f.image.copy(), f.timestamp) for f in frames))
        )
        return frame_set


def run(out, calibrations, cameras, answers, reference=None):
    """Spielt die Eingaben ab und liefert die Ausgabe."""
    replies, output = iter(answers), []
    record_series.run(
        cameras.read,
        {name: (name, c) for name, c in calibrations.items()},
        out,
        lambda prompt: output.append(prompt) or next(replies),
        output.append,
        reference,
    )
    return "\n".join(output)


def meta(folder):
    return json.loads((folder / "meta.json").read_text(encoding="utf-8"))


def series(out):
    return sorted(out.iterdir()) if out.exists() else []


def image_numbers(folder):
    return sorted(int(p.stem.split("-")[1]) for p in folder.glob("cam1-[0-9]*.png"))


@pytest.fixture
def out(tmp_path):
    return tmp_path / "Ordner mit Ümlaut" / "series"


def test_saves_delivered_images_and_times_per_camera(images, only_d15, calibrations, out):
    cameras = FakeCameras(images, only_d15, change_at=2.0)

    run(out, calibrations, cameras, ["", "", "d15", "q"])

    (folder,) = series(out)
    # Vor der ersten Aufnahme liefert die Quelle das Bild der leeren Scheibe
    empty, recorded = cameras.delivered[0], cameras.delivered[1:]
    change = cameras.delivered[round(2.0 / STEP_S)].frames[0].timestamp
    kept = [
        s for s in recorded if change - 0.5 - 0.05 <= s.frames[0].timestamp <= change + 1.0 + 0.05
    ]
    assert image_numbers(folder) == list(range(1, 17))
    assert len(kept) == 16
    for frame in ReplaySource(folder, "empty").read().frames:
        delivered = {f.camera: f.image for f in empty.frames}
        assert np.array_equal(frame.image, delivered[frame.camera])
    saved = meta(folder)
    start = kept[0].frames[0].timestamp
    for number, frame_set in enumerate(kept, start=1):
        delivered = {f.camera: f for f in frame_set.frames}
        replayed = ReplaySource(folder, f"{number:04}").read().frames
        assert [f.camera for f in replayed] == ["cam1", "cam2", "cam3"]
        for frame in replayed:
            assert np.array_equal(frame.image, delivered[frame.camera].image)
            assert saved["times"][frame.camera][number - 1] == pytest.approx(
                delivered[frame.camera].timestamp - start
            )
    assert saved["expected"] == "D15"
    assert saved["cameras"]["cam2"]["unique_id"] == "cam2"
    assert saved["cameras"]["cam2"]["crop_offset"] == [0, 0]
    assert "board_to_image" in saved["cameras"]["cam2"]


def test_records_five_seconds(images, calibrations, out):
    cameras = FakeCameras(images, images)

    record_series.collect(cameras.read)

    assert len(cameras.delivered) == round(record_series.SECONDS / STEP_S) + 1


@pytest.mark.parametrize(
    ("change_at", "first", "last", "warned"),
    [(0.2, 0.0, 1.2, True), (4.8, 4.3, 5.0, True), (2.0, 1.5, 3.0, False)],
)
def test_trims_around_the_motion(
    images, only_d15, calibrations, out, change_at, first, last, warned
):
    cameras = FakeCameras(images, only_d15, change_at + STEP_S)  # 1 Bild für die leere Scheibe

    output = run(out, calibrations, cameras, ["", "", "-", "q"])

    (folder,) = series(out)
    times = meta(folder)["times"]["cam1"]
    assert len(times) == round((last - first) / STEP_S) + 1
    assert times[-1] == pytest.approx(last - first)
    assert meta(folder)["expected"] is None
    assert ("Rand der Aufnahme" in output) == warned


def test_nothing_is_saved_without_motion(images, calibrations, out):
    output = run(out, calibrations, FakeCameras(images, images), ["", "", "q"])

    assert "Keine Bewegung" in output
    assert series(out) == []


def test_discards_the_last_series(images, only_d15, calibrations, out):
    cameras = FakeCameras(images, only_d15, change_at=1.0)

    output = run(out, calibrations, cameras, ["", "v", "", "T99", "0", "v", "q"])

    assert "Noch keine Serie" in output
    assert "Nicht verstanden" in output
    assert "verworfen" in output
    assert series(out) == []


@pytest.mark.parametrize("failure", [OSError("voll"), KeyboardInterrupt()])
def test_abort_while_saving_leaves_no_series(
    images, only_d15, calibrations, out, monkeypatch, failure
):
    written = []

    def write(path, image):
        if len(written) == 10:
            raise failure
        written.append(path)
        path.write_bytes(b"x")

    monkeypatch.setattr("finn_gewinnt.storage.write_image", write)
    cameras = FakeCameras(images, only_d15, change_at=1.0)
    expected = KeyboardInterrupt if isinstance(failure, KeyboardInterrupt) else Exception

    with pytest.raises(expected):
        run(out, calibrations, cameras, ["", "", "D15"])

    assert len(written) == 10
    assert list(out.parent.rglob("*.*")) == []


def test_reports_missing_calibration(tmp_path, capsys):
    assert record_series.main(["--data", str(tmp_path), "--out", str(tmp_path / "s")]) == 1
    assert "Fehler" in capsys.readouterr().err


def test_locked_series_is_kept_and_reported(images, only_d15, calibrations, out, monkeypatch):
    def locked(path, ignore_errors=False):
        if not ignore_errors:
            raise PermissionError("gesperrt")

    cameras = FakeCameras(images, only_d15, change_at=1.0)
    monkeypatch.setattr(record_series.shutil, "rmtree", locked)

    output = run(out, calibrations, cameras, ["", "", "D15", "v", "q"])

    assert "nicht löschen" in output
    assert "1 Serien" in output


class Still:
    def __init__(self, images):
        self.images = images

    def read(self) -> FrameSet:
        return FrameSet(tuple(Frame(name, image, 0.0) for name, image in self.images.items()))


# Die Quelle zählt anders als die Kalibrierung, etwa nach dem Umstecken
SWAPPED = {"cam1": "cam2", "cam2": "cam3", "cam3": "cam1"}


def connect(images, calibrations, delivered):
    return record_series.connect(
        Still(delivered),
        images,
        {name: (f"alt-{name}", c) for name, c in calibrations.items()},
        {name: f"id-{name}" for name in delivered},
    )


def test_assigns_cameras_by_image(images, calibrations):
    delivered = {key: images[name] for name, key in SWAPPED.items()}

    read, assigned = connect(images, calibrations, delivered)

    for frame in read().frames:
        assert np.array_equal(frame.image, images[frame.camera])
    for name, key in SWAPPED.items():
        assert assigned[name] == (f"id-{key}", calibrations[name])


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda image: np.roll(image, 30, axis=1), "verrutscht"),
        (np.zeros_like, "passen nicht zur Kalibrierung"),
    ],
)
def test_rejects_cameras_unfit_for_the_calibration(images, calibrations, change, message):
    delivered = images | {"cam2": change(images["cam2"])}

    with pytest.raises(CameraError, match=message):
        connect(images, calibrations, delivered)


def test_empty_answer_asks_for_the_field_again(images, only_d15, calibrations, out):
    cameras = FakeCameras(images, only_d15, change_at=1.0)

    output = run(out, calibrations, cameras, ["", "", "", " ", "D15", "q"])

    (folder,) = series(out)
    assert meta(folder)["expected"] == "D15"
    assert output.count("- = kein neuer Dart") == 3


def test_warns_if_board_is_not_empty(images, only_d15, calibrations, out):
    # Erstes Bild mit vergessenem Dart, nach dem Ziehen leer
    cameras = FakeCameras(only_d15, images, change_at=STEP_S)

    output = run(out, calibrations, cameras, ["", "", "q"], reference=images)

    assert "Scheibe sieht nicht leer aus" in output
    assert len(cameras.delivered) == 2


@pytest.mark.parametrize(("answer", "reads", "asked"), [("t", 1, True), ("q", 1, False)])
def test_not_empty_board_can_be_accepted_or_left(
    images, only_d15, calibrations, out, answer, reads, asked
):
    cameras = FakeCameras(only_d15, only_d15)

    output = run(out, calibrations, cameras, ["", answer, "q"], reference=images)

    assert len(cameras.delivered) == reads
    assert ("Serie 1" in output) == asked


def test_typed_ahead_input_is_dropped_before_each_question(
    images, only_d15, calibrations, out, monkeypatch
):
    events, replies = [], iter(["", "", "D15", "q"])
    monkeypatch.setattr(record_series, "_drain_keyboard", lambda: events.append("leeren"))
    monkeypatch.setattr("builtins.input", lambda prompt: events.append("Frage") or next(replies))

    record_series.run(
        FakeCameras(images, only_d15, change_at=1.0).read,
        {name: (name, c) for name, c in calibrations.items()},
        out,
        show=lambda text: None,
    )

    assert events == ["leeren", "Frage"] * 4


@pytest.mark.parametrize("platform", ["win32", "darwin"])
def test_drains_the_keyboard_of_a_terminal(platform, monkeypatch):
    pending, flushed = ["\r", "\n"], []
    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setitem(
        sys.modules,
        "msvcrt",
        SimpleNamespace(kbhit=lambda: bool(pending), getwch=lambda: pending.pop(0)),
    )
    monkeypatch.setitem(
        sys.modules,
        "termios",
        SimpleNamespace(TCIFLUSH=0, tcflush=lambda stream, queue: flushed.append(queue)),
    )

    record_series._drain_keyboard()

    assert (pending, flushed) == (([], []) if platform == "win32" else (["\r", "\n"], [0]))


@pytest.fixture
def cropped_reference(images, calibrations, tmp_path):
    """Wie gespeichert: außerhalb des Zuschnitts schwarz."""
    storage.save_calibration(tmp_path, images, {name: name for name in images}, calibrations)
    return storage.load_references(tmp_path)


def test_empty_board_matches_the_cropped_calibration_image(
    images, calibrations, cropped_reference, out
):
    cameras = FakeCameras(images, images)

    output = run(out, calibrations, cameras, ["", "q"], reference=cropped_reference)

    assert "nicht leer" not in output


def test_finds_a_forgotten_dart_against_the_cropped_calibration_image(
    only_d15, calibrations, cropped_reference, out
):
    cameras = FakeCameras(only_d15, only_d15)

    output = run(out, calibrations, cameras, ["", "q"], reference=cropped_reference)

    assert "nicht leer" in output
