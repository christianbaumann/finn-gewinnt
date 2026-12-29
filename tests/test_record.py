import importlib.util
import json
import sys
from pathlib import Path

import pytest

from finn_gewinnt.cameras.source import Frame, FrameSet
from finn_gewinnt.domain.board import polar, score_at

_spec = importlib.util.spec_from_file_location(
    "record", Path(__file__).parents[1] / "tools" / "record.py"
)
record = importlib.util.module_from_spec(_spec)
sys.modules["record"] = record
_spec.loader.exec_module(record)

PLAN = (record.Turn("Test", "Leer.", (record.Aim("D15", 165, 126), record.Aim("20", 134, 0))),)


@pytest.mark.parametrize("aim", [a for turn in record.PLAN for a in turn.darts])
def test_planned_aim_point_lies_in_named_field(aim):
    assert score_at(polar(aim.radius, aim.degrees)).label == aim.field


def run(tmp_path, calibrations, frames, answers):
    """Spielt die Eingaben ab und liefert die Ausgabe."""
    frame_sets = iter(FrameSet(tuple(Frame(n, i, 0.0) for n, i in f.items())) for f in frames)
    replies, output = iter(answers), []
    record.record(
        lambda: next(frame_sets),
        {name: (name, c) for name, c in calibrations.items()},
        tmp_path,
        PLAN,
        lambda prompt: next(replies),
        output.append,
    )
    return "\n".join(output)


def expected(folder):
    return json.loads((folder / "meta.json").read_text(encoding="utf-8"))["expected"]


def test_records_reports_and_resumes(images, only_d15, calibrations, tmp_path):
    output = run(tmp_path, calibrations, [images, only_d15], ["", "", "q"])

    assert "Erkannt: D15 (sicher, 3 Kameras)  richtig" in output
    assert expected(tmp_path / "dart-01") == "D15"

    output = run(tmp_path, calibrations, [only_d15, only_d15], ["", "0", ""])

    assert "Wurf 2 von 2" in output
    assert "Fertig: 1 von 2 richtig" in output
    assert expected(tmp_path / "dart-02") == "0"


def test_last_throw_can_be_repeated(images, only_d15, calibrations, tmp_path):
    frames = [images, only_d15, only_d15]

    output = run(tmp_path, calibrations, frames, ["", "T99", "7", "z", "", "q"])

    assert "Nicht verstanden" in output
    assert "Wurf 1 verworfen" in output
    assert expected(tmp_path / "dart-01") == "D15"


def test_last_throw_of_a_turn_can_be_repeated(images, only_d15, calibrations, tmp_path):
    frames = [images, only_d15, only_d15, only_d15]

    output = run(tmp_path, calibrations, frames, ["", "", "0", "z", "25", ""])

    assert "Wurf 2 verworfen" in output
    assert expected(tmp_path / "dart-02") == "25"
