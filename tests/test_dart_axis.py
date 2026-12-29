import numpy as np
import pytest

from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision.dart_axis import find_dart_axis
from finn_gewinnt.vision.locate import Confidence, locate


def detect(before, after, calibrations):
    axes = {n: find_dart_axis(before[n], after[n], c) for n, c in calibrations.items()}
    return locate([calibrations[n].to_board(a) for n, a in axes.items() if a])


def test_dart_with_tip_at_image_edge_is_scored(images, only_d15, calibrations):
    hit = detect(images, only_d15, calibrations)

    assert score_at(hit.point).label == "D15"
    assert (hit.cameras, hit.confidence) == (3, Confidence.SURE)


def test_darts_already_in_board_do_not_change_result(without_d15, darts, calibrations):
    hit = detect(without_d15, darts, calibrations)

    assert score_at(hit.point).label == "D15"


@pytest.mark.parametrize(
    "factor", [1.0, 0.75, 1.35, 0.5], ids=["unverändert", "Schatten", "heller", "dunkler"]
)
def test_no_axis_without_new_object(factor, images, calibrations):
    after = np.clip(images["cam1"] * factor, 0, 255).astype(np.uint8)

    assert find_dart_axis(images["cam1"], after, calibrations["cam1"]) is None
