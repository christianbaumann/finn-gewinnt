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


def test_shaft_broken_into_short_pieces_still_counts():
    """cam3 sieht den schwarzen Schaft nur stückweise, die anderen beiden fast parallel."""
    expected, found, hit = record.evaluate(THROWS[0].parent / "dart-13")

    assert (found, hit.cameras) == (expected, 3)
