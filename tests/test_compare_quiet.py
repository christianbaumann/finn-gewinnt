import json
import shutil
from pathlib import Path

import cv2
import numpy as np
import pytest
from sequence import FRAME_S, calibrations, hand, throw

from finn_gewinnt import storage
from finn_gewinnt.cameras.source import Frame, FrameSet
from finn_gewinnt.vision import scene
from finn_gewinnt.vision.dart_axis import change_mask
from tools import compare_quiet

VALUES = (0.3, 0.1)


def write_series(folder, empty, segments, expected):
    """Serie wie von tools.record_series: je Abschnitt ein Bild und seine Dauer in Sekunden."""
    matrices = calibrations()
    ids = {name: name for name in matrices}

    def save(images, label):
        frames = FrameSet(tuple(Frame(n, i, 0.0) for n, i in images.items()))
        storage.save_frames(frames, folder, label, ids, matrices, crop=False)

    save(empty, "empty")
    count = 0
    for images, seconds in segments:
        first = count + 1
        save(images, f"{first:04}")
        count += round(seconds / FRAME_S)
        for number in range(first + 1, count + 1):
            for name in images:
                shutil.copy(folder / f"{name}-{first:04}.png", folder / f"{name}-{number:04}.png")
    meta_path = folder / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    # Kameras liefern versetzt
    times = {
        name: [offset * 0.01 + i * FRAME_S for i in range(count)]
        for offset, name in enumerate(sorted(ids))
    }
    meta |= {"times": times, "expected": expected}
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    return folder


def readings(folder):
    series = compare_quiet.load_series(folder)
    return series, compare_quiet.compare([series], VALUES)[0]


def pasted(images, source, before, after):
    """Nur der Dart, um den sich `after` von `before` unterscheidet, auf `images`."""
    result = {}
    for name, image in images.items():
        dart = change_mask(before[name], after[name]).astype(bool)
        result[name] = image.copy()
        result[name][dart] = source[name][dart]
    return result


@pytest.fixture(scope="module")
def images():
    return {"empty": throw(1, "before"), "first": throw(1, "after"), "second": throw(2, "after")}


def test_short_value_reads_pause_in_motion_twice(tmp_path, images):
    empty, first, second = images["empty"], images["first"], images["second"]
    elsewhere = pasted(empty, second, first, second)
    folder = write_series(
        tmp_path / "pause", empty, [(empty, 0.5), (elsewhere, 0.2), (first, 1.0)], "D20"
    )
    series, result = readings(folder)
    assert result[0.3].verdict(series.expected) == compare_quiet.RIGHT
    # Der in der Pause gelesene Dart, danach der an anderer Stelle ohne Achse
    assert result[0.1].verdict(series.expected) == compare_quiet.WRONG
    assert len(result[0.1].events) == 2
    assert result[0.1].delay < result[0.3].delay
    text = compare_quiet.report([(series, result)], VALUES)
    assert "0,10 s  pause  Soll D20" in text
    assert "es bleibt bei 0,30 s" in text
    # Windows-Konsole
    text.encode("cp1252")


def test_any_hit_is_an_error_without_expected_dart(tmp_path, images):
    empty, first = images["empty"], images["first"]
    folder = write_series(tmp_path / "null", empty, [(empty, 0.5), (first, 1.0)], None)
    series, result = readings(folder)
    assert [result[v].verdict(series.expected) for v in VALUES] == [compare_quiet.GHOST] * 2
    assert "Schon mit 0,30 s falsch" in compare_quiet.report([(series, result)], VALUES)


def test_stuck_dart_does_not_count(tmp_path, images):
    empty, first, second = images["empty"], images["first"], images["second"]
    folder = write_series(
        tmp_path / "stuck", empty, [(first, 0.5), (hand(first), 0.2), (second, 1.0)], "D6"
    )
    series, result = readings(folder)
    for value in VALUES:
        assert result[value].darts == ("D6",)


def crowded(images):
    """Wie mehrere steckende Darts: gemeinsam mehr Fläche, als `Scene` einer Hand zutraut."""
    result = {}
    for name, calibration in calibrations().items():
        corners = np.array([(-120.0, -110.0), (-30.0, -110.0), (-30.0, -20.0), (-120.0, -20.0)])
        result[name] = images[name].copy()
        cv2.fillConvexPoly(result[name], calibration.project(corners).astype(int), (40, 40, 40))
    return result


def test_many_stuck_darts_are_known_from_the_start(tmp_path, images):
    empty, first, second = images["empty"], images["first"], images["second"]
    stuck = crowded(first)
    thrown = pasted(stuck, second, first, second)
    folder = write_series(
        tmp_path / "voll", empty, [(stuck, 0.5), (hand(stuck), 0.2), (thrown, 1.0)], "D6"
    )
    series, result = readings(folder)
    assert result[0.3].darts == ("D6",)


def test_pulling_darts_is_right_without_expected_dart(tmp_path, images):
    empty, first = images["empty"], images["first"]
    folder = write_series(
        tmp_path / "pull", empty, [(first, 0.5), (hand(first), 0.2), (empty, 1.0)], None
    )
    series, result = readings(folder)
    assert result[0.3].events == ("Darts gezogen",)
    assert result[0.3].verdict(series.expected) == compare_quiet.RIGHT


def test_quiet_time_of_program_stays(tmp_path, images):
    empty, first = images["empty"], images["first"]
    folder = write_series(tmp_path / "one", empty, [(empty, 0.2), (first, 0.5)], "D20")
    series = compare_quiet.load_series(folder)
    compare_quiet.play(series, compare_quiet._load_images(series), 0.05)
    assert scene.QUIET_S == 0.3


def test_smallest_value_allows_no_gap():
    values = (0.3, 0.25, 0.2, 0.15)
    assert compare_quiet.smallest_safe(values, {0.2}) == 0.25
    assert compare_quiet.smallest_safe(values, {0.25}) == 0.3
    assert compare_quiet.smallest_safe(values, set()) == 0.15


def fake_result(name, expected, **events):
    series = compare_quiet.Series(Path(name), {}, {}, expected)
    readings = {
        value: compare_quiet.Reading(
            events[key], tuple(e.split()[0] for e in events[key] if e.startswith("D")), None
        )
        for value, key in zip(VALUES, ("long", "short"), strict=True)
    }
    return series, readings


def test_deviation_counts_even_if_long_value_reads_wrong():
    results = [
        fake_result("gut", "D20", long=("D20 sicher",), short=("D20 sicher",)),
        fake_result("daneben", "D20", long=("D1 sicher",), short=("D1 sicher", "unerkannt")),
    ]
    assert "es bleibt bei 0,30 s" in compare_quiet.report(results, VALUES)


def test_series_without_dart_alone_allow_no_shorter_value():
    results = [
        fake_result("hand", None, long=(), short=()),
        fake_result("daneben", "D20", long=(), short=()),
    ]
    text = compare_quiet.report(results, VALUES)
    assert "Kein Wurf mit 0,30 s richtig gelesen, es bleibt bei 0,30 s." in text


def test_incomplete_series_is_named_and_fails(tmp_path, images, capsys):
    empty, first = images["empty"], images["first"]
    folder = write_series(tmp_path / "kaputt", empty, [(empty, 0.1), (first, 0.1)], "D20")
    (folder / "cam2-0003.png").unlink()
    assert compare_quiet.main(["--series", str(tmp_path)]) == 1
    assert "kaputt" in capsys.readouterr().err


def test_unreadable_image_is_named_and_fails(tmp_path, images, capsys):
    empty, first = images["empty"], images["first"]
    folder = write_series(tmp_path / "defekt", empty, [(empty, 0.1), (first, 0.1)], "D20")
    (folder / "cam2-0003.png").write_bytes(b"kein Bild")
    assert compare_quiet.main(["--series", str(tmp_path), "--values", "0,2"]) == 1
    assert "defekt" in capsys.readouterr().err


def test_no_series_is_an_error(tmp_path):
    assert compare_quiet.main(["--series", str(tmp_path)]) == 1
