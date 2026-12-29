import pytest

from finn_gewinnt.measure import summarize


def test_reports_rate_dropouts_and_skew():
    steady = [i / 10 for i in range(10)]
    late = [t + 0.01 for t in steady if t != 0.5]

    first, second = summarize({"cam1": (steady, 0), "cam2": (late, 2)}, 0.0, 1.0, 10)

    assert (first.fps, first.dropouts, first.skew_ms) == (10, 0, 0)
    assert (second.fps, second.dropouts, second.failures) == (9, 1, 2)
    assert second.longest_gap_ms == pytest.approx(200)
    assert second.skew_ms == pytest.approx(18, abs=1)


def test_camera_without_frames():
    stats = summarize({"cam1": ([0.0], 0), "cam2": ([], 5)}, 0.0, 1.0, 10)

    assert (stats[1].fps, stats[1].longest_gap_ms, stats[1].skew_ms) == (0, 1000, None)


def test_camera_that_stops_early_counts_as_gap():
    steady = [i / 10 for i in range(30)]

    _, dead = summarize({"cam1": (steady, 0), "cam2": (steady[:10], 0)}, 0.0, 3.0, 10)

    assert dead.dropouts == 1
    assert dead.longest_gap_ms == pytest.approx(2100)
    assert dead.skew_ms == 0
