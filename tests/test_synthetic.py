"""Schwierige Lagen an künstlichen Aufnahmen, je Ordner `fixtures/synth-*` ein Dart.

Die Bilder zeigen nur die Umgebung der Darts, der Rest ist schwarz. Das bestätigte Feld
steht in meta.json.
"""

from pathlib import Path

import pytest

from finn_gewinnt import storage
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision.scene import recognize

FOLDERS = sorted((Path(__file__).parent / "fixtures").glob("synth-*"))


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda f: f.name)
def test_synthetic_dart_is_scored(folder):
    _, (dart,) = storage.load_turn(folder)
    calibrations = {name: c for name, (_, c) in storage.load_calibrations(folder).items()}
    images = [storage.load_images(folder, label) for label in (dart.before, dart.after, dart.empty)]

    hit = recognize(*images, calibrations, dart.changed).hit

    assert hit and score_at(hit.point).label == dart.field
