"""Falsch gelesene echte Würfe, je Ordner `fixtures/real-*` ein Ereignis.

Die Bilder sind vollständig. Das Soll steht in meta.json: `expected` bei mehreren Darts, sonst
das bestätigte Feld. Ohne bestätigtes Ergebnis wird kein Treffer erwartet.
"""

from pathlib import Path

import pytest

from finn_gewinnt import storage
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision.scene import recognize

FIXTURES = Path(__file__).parent / "fixtures"
# Noch nicht lösbar, je Ordner die Ursache
UNSOLVED = {
    "real-neighbour-1": "Achsen enden neben steckendem Dart vor der Spitze, 1 statt 20",
    "real-hidden-tip-1": "steckender Dart verdeckt in cam3 die Spitze, 20 statt 5",
    "real-one-axis-1": "nur cam3 findet eine Achse, in cam2 steckende Darts davor",
    "real-one-axis-2": "nur cam2 findet eine Achse",
    "real-parallel-1": "beide Achsen enden vor der Spitze, kein Schnittpunkt",
    "real-double-1": "zwei Darts, die Achsen der Kameras mischen sich, nur ein Treffer",
    "real-double-2": "zwei Darts, nur ein Treffer",
    "real-double-3": "zwei Darts, die Achsen der Kameras mischen sich, 0 statt D19 und 8",
}
NAMES = [
    pytest.param(
        f.name,
        marks=pytest.mark.xfail(strict=True, raises=AssertionError, reason=UNSOLVED[f.name]),
    )
    if f.name in UNSOLVED
    else f.name
    for f in sorted(FIXTURES.glob("real-*"))
]


@pytest.mark.parametrize("name", NAMES)
def test_real_darts_are_scored(name):
    folder = FIXTURES / name
    _, (dart,) = storage.load_turn(folder)
    calibrations = {camera: c for camera, (_, c) in storage.load_calibrations(folder).items()}
    images = [storage.load_images(folder, label) for label in (dart.before, dart.after, dart.empty)]

    hit = recognize(*images, calibrations, dart.changed).hit

    expected = (dart.field,) if dart.expected is None else dart.expected
    found = [score_at(hit.point).label] if hit else []
    assert sorted(found) == sorted(field for field in expected if field)
