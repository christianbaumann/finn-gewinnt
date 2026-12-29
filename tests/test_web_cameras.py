import numpy as np
import pytest

from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.source import CameraMissingError, Frame, FrameSet
from finn_gewinnt.web.cameras import LiveCatalog


class FakeCameras:
    def __init__(self, indices):
        self.indices = indices

    def read(self):
        return FrameSet(
            tuple(
                Frame(f"cam{n}", np.full((1, 1), index), 0.0)
                for n, index in enumerate(self.indices, start=1)
            )
        )

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass


@pytest.fixture(autouse=True)
def cameras(monkeypatch):
    found = [live.CameraInfo(i, "Kamera", unique_id, True) for i, unique_id in enumerate("cab")]
    monkeypatch.setattr(live, "list_cameras", lambda: found)
    monkeypatch.setattr(live, "LiveCameras", FakeCameras)


def test_lists_and_captures_by_unique_id():
    catalog = LiveCatalog()

    assert [c.unique_id for c in catalog.cameras()] == ["a", "b", "c"]
    assert [int(f.image[0, 0]) for f in catalog.capture(["a", "b", "c"])] == [1, 2, 0]


def test_unknown_unique_id_is_reported():
    with pytest.raises(CameraMissingError, match="ID x"):
        LiveCatalog().capture(["x"])
