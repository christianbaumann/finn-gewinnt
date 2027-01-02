import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "measure_time", Path(__file__).parents[1] / "tools" / "measure_time.py"
)
measure_time = importlib.util.module_from_spec(_spec)
sys.modules["measure_time"] = measure_time
_spec.loader.exec_module(measure_time)

FIXTURE = Path(__file__).parent / "fixtures" / "real-tip-1"


def test_report_names_median_and_slowest_dart_including_the_rest_time():
    timings = [
        measure_time.Timing("turns/a Dart 1", 0.1, 0.2, False),
        measure_time.Timing("turns/a Dart 2", 0.2, 0.3, True, further=0.1),
        measure_time.Timing("turns/a Dart 3", 0.1, 0.1, False),
    ]

    report = measure_time.format_report(timings)

    assert "3 Darts" in report
    assert "Median 0.60 s, max. 0.90 s" in report
    assert "Weitere Darts          Median 0.00 s, max. 0.10 s" in report
    assert 'davon "knapp" (1)' in report
    assert report.endswith("Langsamster: turns/a Dart 2")


def test_saved_turns_in_a_folder_with_umlauts_are_timed(tmp_path, capsys):
    turns = tmp_path / "Würfe für Jörg"
    shutil.copytree(FIXTURE, turns / "real-tip-1")

    assert measure_time.main([str(turns)]) == 0

    output = capsys.readouterr().out
    assert "1 Darts" in output
    assert "3D-Dart" in output
    assert "Weitere Darts" in output


@pytest.mark.parametrize("content", (None, "{"))
def test_missing_or_broken_turns_end_with_an_error(tmp_path, capsys, content):
    if content:
        (tmp_path / "turn").mkdir()
        (tmp_path / "turn" / "meta.json").write_text(content, encoding="utf-8")

    assert measure_time.main([str(tmp_path)]) == 1

    assert capsys.readouterr().err
