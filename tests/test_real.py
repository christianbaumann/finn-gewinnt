"""Falsch gelesene echte Würfe, je Ordner `fixtures/real-*` ein Dart.

Die Bilder sind vollständig. Das bestätigte Feld steht in meta.json, ohne bestätigtes
Ergebnis wird kein Treffer erwartet.
"""

from pathlib import Path

import pytest

from finn_gewinnt import storage
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision.scene import recognize

FIXTURES = Path(__file__).parent / "fixtures"
CAUSES = {
    # Nachbar
    "real-beside-stuck-3": "cam2 folgt dem Flügel statt dem Barrel, ohne Korrektur T13 statt 13",
}


def _case(name: str):
    cause = CAUSES.get(name)
    marks = pytest.mark.xfail(reason=cause, raises=AssertionError, strict=True) if cause else ()
    return pytest.param(name, marks=marks)


@pytest.mark.parametrize("name", [_case(f.name) for f in sorted(FIXTURES.glob("real-*"))])
def test_real_dart_is_scored(name):
    folder = FIXTURES / name
    _, (dart,) = storage.load_turn(folder)
    calibrations = {camera: c for camera, (_, c) in storage.load_calibrations(folder).items()}
    images = [storage.load_images(folder, label) for label in (dart.before, dart.after, dart.empty)]

    hit = recognize(*images, calibrations, dart.changed).hit

    assert (score_at(hit.point).label if hit else None) == dart.field
