import numpy as np
import pytest

from finn_gewinnt import storage
from finn_gewinnt.cameras.source import RecordingError
from finn_gewinnt.image_file import read_image, write_image


@pytest.mark.parametrize("name", ["Jürgen", "Łukasz"])
def test_calibration_is_saved_and_loaded_below_a_special_folder(
    name, tmp_path, images, calibrations
):
    folder = tmp_path / name / "calibration"

    storage.save_calibration(folder, images, {n: n for n in images}, calibrations)

    assert storage.load_calibrations(folder).keys() == images.keys()
    assert all(image.any() for image in storage.load_references(folder).values())


def test_unreadable_image_is_reported(tmp_path):
    for content in (b"", b"kein Bild"):
        (tmp_path / "cam1.png").write_bytes(content)
        with pytest.raises(RecordingError, match="cam1.png fehlt oder ist unlesbar"):
            read_image(tmp_path / "cam1.png")


def test_unwritable_image_is_reported(tmp_path):
    with pytest.raises(RecordingError, match="lässt sich nicht schreiben"):
        write_image(tmp_path / "fehlt" / "cam1.png", np.zeros((2, 2, 3), np.uint8))
