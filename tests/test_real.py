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
    # Achse
    "real-tip-1": "Schnittpunkt knapp jenseits des Drahts: 1 statt 18",
    "real-tip-2": "Schnittpunkt knapp jenseits des Drahts: 16 statt D7",
    "real-tip-3": "Achsen widersprechen sich, cam3 schief: 7 statt 16",
    "real-tip-4": "Schnittpunkt knapp jenseits des Drahts, Nachbar dicht daneben: 20 statt 5",
    # Nachbar
    "real-beside-stuck-1": "Achse in cam3 liegt auf den Flights: 9 statt 14",
    "real-beside-stuck-2": "Schaft in cam2 verdeckt, dort keine Achse: nichts statt 5",
    "real-beside-stuck-3": "Achse in cam2 liegt auf den Flights: T13 statt 13",
    # Bewegt
    "real-moved-only-1": "Nur der steckende Dart hat sich bewegt: 7 statt kein Treffer",
}


@pytest.mark.parametrize(
    "name",
    [
        pytest.param(
            name, marks=pytest.mark.xfail(reason=cause, raises=AssertionError, strict=True)
        )
        for name, cause in CAUSES.items()
    ],
)
def test_real_dart_is_scored(name):
    folder = FIXTURES / name
    _, (dart,) = storage.load_turn(folder)
    calibrations = {camera: c for camera, (_, c) in storage.load_calibrations(folder).items()}
    images = [storage.load_images(folder, label) for label in (dart.before, dart.after, dart.empty)]

    hit = recognize(*images, calibrations, dart.changed).hit

    assert (score_at(hit.point).label if hit else None) == dart.field
