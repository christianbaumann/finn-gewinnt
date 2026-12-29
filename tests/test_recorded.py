"""Abnahme an den mit tools/record.py aufgenommenen Einzelwürfen."""

from pathlib import Path

from test_record import record

THROWS = sorted((Path(__file__).parent / "fixtures").glob("dart-*"))
MIN_SHARE = 0.9


def test_recorded_throws_are_scored():
    results = {folder.name: record.evaluate(folder)[:2] for folder in THROWS}

    wrong = {name: r for name, r in results.items() if r[0] != r[1]}
    assert THROWS
    assert len(wrong) <= len(THROWS) * (1 - MIN_SHARE), wrong
