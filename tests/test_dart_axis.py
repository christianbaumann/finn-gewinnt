from pathlib import Path

import cv2
import numpy as np
import pytest
from sequence import calibrations as recorded_calibrations
from sequence import throw

from finn_gewinnt import storage
from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision import dart_axis
from finn_gewinnt.vision.dart_axis import (
    MIN_PART_PX,
    _consensus,
    _dart_pixels,
    _parts,
    _shaft_points,
    _shaft_slices,
    _wide_ahead,
    _with_fragments,
    _without_stuck_darts,
    _without_wide_areas,
    change_mask,
    disc_mask,
    find_dart_axis,
)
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


def test_movement_beside_dart_axis_does_not_pull_tip_off_the_board():
    """Etwa eine Person im Hintergrund, deren Umriss fast die Dartachse verlängert."""
    before, after = (throw(4, label)["cam1"] for label in ("before", "after"))
    calibration = recorded_calibrations()["cam1"]
    _, tip = find_dart_axis(before, after, calibration)

    moved = cv2.line(after.copy(), (652, 155), (666, 55), (255, 0, 255), 7)

    assert find_dart_axis(before, moved, calibration)[1] == pytest.approx(tip, abs=10)


def test_dart_in_number_ring_is_found():
    """Der Dart steckt neben der Wertung und ragt im Bild von der Scheibe weg."""
    before = throw(1, "before")["cam1"]
    calibration = recorded_calibrations()["cam1"]
    point = board.polar(205, 180)
    x, y = calibration.project(np.array([(point.x, point.y)]))[0].round().astype(int)
    after = cv2.line(before.copy(), (int(x), int(y)), (int(x) + 10, int(y) - 100), (255, 0, 255), 8)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx((x, y), abs=10)


def _dart_above_board(gap_px: int):
    """Ein Dart, der im Bild gap_px über dem oberen Scheibenrand endet."""
    before = throw(1, "before")["cam1"]
    calibration = recorded_calibrations()["cam1"]
    x, top = min(
        ((c, r) for r, c in np.argwhere(disc_mask(calibration, board.BOARD_RADIUS))),
        key=lambda p: p[1],
    )
    end = (int(x), int(top) - gap_px)
    # Rechteck statt Linie: genaues Ende
    after = before.copy()
    after[end[1] - 90 : end[1] + 1, end[0] - 4 : end[0] + 5] = (255, 0, 255)
    return before, after, calibration, end


@pytest.mark.parametrize("gap, found", [(28, True), (33, False)])
def test_dart_beside_the_board_is_found_up_to_a_limit(gap, found):
    before, after, calibration, end = _dart_above_board(gap)

    axis = find_dart_axis(before, after, calibration)

    assert (axis is not None and np.linalg.norm(np.subtract(axis[1], end)) < 10) == found


@pytest.mark.parametrize(
    "side, gap, found",
    [(10, 20, True), (12, 20, False), (12, 6, True)],
    ids=["Krümel zählt nicht", "Fleck in der Scheibe", "knapp daneben trotz Fleck"],
)
def test_change_on_the_board_keeps_the_search_close_to_it(side, gap, found):
    """Liegt etwas in der Scheibe, ist weiter außen eher Bewegung im Hintergrund."""
    before, after, calibration, _ = _dart_above_board(gap)
    x, y = calibration.project(np.array([(0.0, 0.0)]))[0].round().astype(int)
    after[y : y + side, x : x + side] = (255, 0, 255)

    assert (find_dart_axis(before, after, calibration) is not None) == found


CAMERAS = ["cam1", "cam2", "cam3"]
DART_COLOR = (255, 0, 255)


def _bar(image, start, end, width):
    ends = [tuple(int(v) for v in np.round(p)) for p in (start, end)]
    return cv2.line(image.copy(), *ends, DART_COLOR, width)


def _spot(name):
    """Leere Scheibe, eine Stelle darauf und die dort mögliche Dartrichtung."""
    calibration = recorded_calibrations()[name]
    spot = calibration.project(np.array([(0.0, 0.0)]))[0]
    return throw(1, "before")[name], calibration, spot, calibration.dart_direction(spot)


@pytest.mark.parametrize("name", CAMERAS)
@pytest.mark.parametrize("width", [8, 45], ids=["länglich", "unförmig"])
def test_change_across_possible_dart_direction_is_no_dart(width, name):
    before, calibration, spot, (dx, dy) = _spot(name)
    across = 50 * np.array([-dy, dx])

    after = _bar(before, spot - across, spot + across, width)

    assert find_dart_axis(before, after, calibration) is None


@pytest.mark.parametrize("name", CAMERAS)
def test_dart_is_found_beside_larger_impossible_change(name):
    before, calibration, spot, direction = _spot(name)
    across = np.array([-direction[1], direction[0]])
    dart = _bar(before, spot, spot + 80 * direction, 8)
    # Größer als der Dart und nicht in seiner Verlängerung
    beside = spot - 50 * direction
    after = _bar(dart, beside + 20 * across, beside + 160 * across, 12)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx(spot, abs=10)


@pytest.mark.parametrize("name", CAMERAS)
def test_tip_is_found_when_flights_look_narrower_than_shaft(name):
    before, calibration, spot, direction = _spot(name)
    middle, end = spot + 50 * direction, spot + 100 * direction
    after = _bar(_bar(before, spot, middle, 14), middle, end, 6)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx(spot, abs=10)


@pytest.mark.parametrize("name", CAMERAS)
def test_broken_shaft_is_found_beside_impossible_change(name):
    before, calibration, spot, direction = _spot(name)
    across = np.array([-direction[1], direction[0]])
    after = before
    for start in (0, 45):
        after = _bar(after, spot + start * direction, spot + (start + 25) * direction, 10)
    beside = spot - 50 * direction
    after = _bar(after, beside + 20 * across, beside + 160 * across, 12)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx(spot, abs=10)


@pytest.mark.parametrize("name", CAMERAS)
def test_long_blob_that_is_mostly_flights_does_not_give_the_axis(name):
    """Flights mit einem Rest Schaft sind länglich, das Stück davor zeigt die Richtung."""
    before, calibration, spot, direction = _spot(name)
    flights = spot + 170 * direction
    toward_tip = _rotated(-direction, 30)
    after = _bar(before, flights - 45 * direction, flights + 45 * direction, 40)
    after = _bar(after, flights - 45 * direction, flights - 80 * direction, 8)
    end = flights + 150 * toward_tip
    after = _bar(after, end - 20 * toward_tip, end, 14)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx(end, abs=10)


@pytest.mark.parametrize("name", CAMERAS)
def test_narrow_blob_is_not_turned_toward_a_piece_beside_its_line(name):
    before, calibration, spot, direction = _spot(name)
    center = spot + 90 * direction
    after = _bar(before, center - 40 * direction, center + 40 * direction, 8)
    after = _spot_on(after, center + 100 * _rotated(-direction, 30), 7)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx(center - 44 * direction, abs=8)


def _selected(before, after, calibration):
    target = disc_mask(calibration, board.BOARD_RADIUS)
    parts = _parts(change_mask(before, after))
    pixels, _ = _dart_pixels(parts, target, calibration, rest=False)
    return parts, pixels


@pytest.mark.parametrize("name", CAMERAS)
def test_two_wide_fragments_count_once(name):
    before, calibration, spot, direction = _spot(name)
    after = before
    for start in (0, 88):
        after = _bar(after, spot + start * direction, spot + (start + 38) * direction, 34)

    parts, pixels = _selected(before, after, calibration)

    assert len(parts) == 2
    assert len(pixels) == sum(len(part) for part in parts)


@pytest.mark.parametrize("name", CAMERAS)
def test_wide_blob_without_pieces_ahead_keeps_what_lies_behind(name):
    before, calibration, spot, direction = _spot(name)
    after = _bar(before, spot + 40 * direction, spot + 140 * direction, 40)
    after = _bar(after, spot + 185 * direction, spot + 215 * direction, 8)

    parts, pixels = _selected(before, after, calibration)

    assert len(parts) == 2
    assert len(pixels) == sum(len(part) for part in parts)


def test_long_piece_short_of_the_board_counts_with_its_rest_on_it():
    """Ein steckender Dart verdeckt den Schaft bis auf ein kleines Stück vor dem Rand."""
    before, after, calibration, (x, y) = _dart_above_board(20)
    after[y + 35 : y + 51, x - 4 : x + 5] = (255, 0, 255)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx((x, y + 50), abs=10)


@pytest.mark.parametrize("name", CAMERAS)
@pytest.mark.parametrize("turn", [-30, 30])
def test_wide_blob_with_shaft_at_its_front_keeps_its_axis(turn, name):
    """Der Schaft gehört schon zum Fleck, ein Krümel schräg davor ändert nichts."""
    before, calibration, spot, direction = _spot(name)
    after = _bar(before, spot, spot + 70 * direction, 8)
    after = _bar(after, spot + 70 * direction, spot + 160 * direction, 40)
    after = _spot_on(after, spot + 115 * direction + 100 * _rotated(-direction, turn), 8)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx(spot, abs=10)


def test_small_rest_on_the_board_does_not_beat_a_dart_farther_out():
    """Erst alle Weiten ohne das Stück neben der Scheibe durchsuchen."""
    before, after, calibration, end = _dart_above_board(6)
    disc = disc_mask(calibration, board.BOARD_RADIUS)
    x = end[0] + 90
    y = int(np.argmax(disc[:, x])) - 25
    after[y - 90 : y + 1, x - 4 : x + 5] = (255, 0, 255)
    after[y + 40 : y + 56, x - 4 : x + 5] = (255, 0, 255)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx(end, abs=10)


def test_refit_without_wide_areas_ignores_a_piece_short_of_the_board(monkeypatch):
    before, after, calibration, (x, y) = _dart_above_board(6)
    rest = np.zeros(after.shape[:2], np.uint8)
    rest[y - 140 : y - 49, x - 4 : x + 5] = 1
    rest[y + 20 : y + 36, x - 4 : x + 5] = 1
    monkeypatch.setattr(dart_axis, "_wide_ahead", lambda *found: True)
    monkeypatch.setattr(dart_axis, "_without_wide_areas", lambda mask: rest)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx((x, y), abs=10)


def _rotated(direction, degrees):
    angle = np.radians(degrees)
    turn = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    return turn @ direction


@pytest.mark.parametrize("name", CAMERAS)
@pytest.mark.parametrize("degrees", [-38, 0, 38, -55, 55])
def test_shaft_pieces_beyond_flights_give_the_axis(degrees, name):
    """Stücke zu kurz für eine eigene Richtung, etwa zwischen steckenden Darts."""
    before, calibration, spot, direction = _spot(name)
    flights = spot + 170 * direction
    toward_tip = _rotated(-direction, degrees)
    after = cv2.circle(before.copy(), tuple(int(v) for v in flights.round()), 30, DART_COLOR, -1)
    for start in (60, 125):
        after = _bar(after, flights + start * toward_tip, flights + (start + 25) * toward_tip, 7)
    end = flights + 150 * toward_tip

    axis = find_dart_axis(before, after, calibration)

    # So weit neben der erwarteten Richtung wird nicht mehr gesucht
    found = axis is not None and np.linalg.norm(np.array(axis[1]) - end) < 10
    assert found == (abs(degrees) < 40)


def _two_rows(first: int, second: int, x: float, y: float, degrees: float) -> np.ndarray:
    """Mitten von Scheibchen auf zwei Geraden, die zweite beginnt bei (x, y)."""
    steps = 4.0 * np.arange(second)[:, None]
    return np.vstack(
        [
            np.c_[4.0 * np.arange(first), np.zeros(first)],
            (x, y) + steps * _rotated(np.array([1.0, 0.0]), degrees),
        ]
    )


def test_weakly_supported_line_gives_way_to_the_longest_one():
    """Die Anpassung an alle bleibt an 13 Scheibchen hängen, auf einer Geraden liegen 16."""
    assert len(_shaft_points(_two_rows(8, 16, 40, 20, 10))) == 16


def test_line_with_enough_support_is_kept():
    """Auch wenn auf einer anderen Geraden mehr Scheibchen lägen."""
    centers = _two_rows(8, 13, 40, 20, 20)

    assert len(_consensus(centers)) == 16
    assert len(_shaft_points(centers)) == 14


@pytest.mark.parametrize("beside, count", [(2.3, 11), (2.7, 10)])
def test_only_slices_close_to_the_line_support_it(beside, count):
    centers = np.vstack([np.c_[10.0 * np.arange(10), np.zeros(10)], (45, beside)])

    assert len(_consensus(centers)) == count


@pytest.mark.parametrize("name", ["cam1", "cam3"])
def test_wide_area_in_front_of_the_tail_does_not_turn_the_axis(name):
    """Flights sitzen am Ende, was weiter vorn so breit ist, verdeckt nur den Schaft."""
    before, calibration, spot, direction = _spot(name)
    across = np.array([-direction[1], direction[0]])
    after = _bar(before, spot, spot + 160 * direction, 8)
    area = tuple(int(v) for v in (spot + 60 * direction + 40 * across).round())
    cv2.circle(after, area, 55, DART_COLOR, -1)

    tail, tip = np.array(find_dart_axis(before, after, calibration))

    assert (tail - tip) @ direction / np.linalg.norm(tail - tip) > np.cos(np.radians(5))


@pytest.mark.parametrize("name", CAMERAS)
def test_narrow_flight_part_beside_the_shaft_does_not_turn_the_axis(name):
    """Halb sichtbare Flights sind so schmal wie ein Schaft, liegen aber hinten und daneben."""
    before, calibration, spot, direction = _spot(name)
    beside = 14 * np.array([-direction[1], direction[0]])
    after = _bar(before, spot, spot + 110 * direction, 8)
    after = _bar(after, spot + 110 * direction + beside, spot + 180 * direction + beside, 20)

    tail, tip = np.array(find_dart_axis(before, after, calibration))

    assert tip == pytest.approx(spot, abs=6)
    assert (tail - tip) @ direction / np.linalg.norm(tail - tip) > np.cos(np.radians(1.5))


@pytest.mark.parametrize("name", CAMERAS)
def test_narrow_flight_part_behind_wide_flights_does_not_turn_a_short_shaft(name):
    """Zu wenig Schaft für die Linie davor, die breiten Flights trennen ihn vom Rest."""
    before, calibration, spot, direction = _spot(name)
    beside = 9 * np.array([-direction[1], direction[0]])
    after = _bar(before, spot, spot + 24 * direction, 8)
    after = _bar(after, spot + 56 * direction, spot + 100 * direction, 38)
    after = _bar(after, spot + 125 * direction + beside, spot + 160 * direction + beside, 20)

    tail, tip = np.array(find_dart_axis(before, after, calibration))

    assert (tail - tip) @ direction / np.linalg.norm(tail - tip) > np.cos(np.radians(2))


def _split_by_wide(front: int, rear: int, turn: float = 0, second: int | None = None):
    """`front` schmale Scheibchen ab der Spitze, eine breite Stelle, `rear` schmale dahinter.

    `turn` dreht die Reihe aus der Dartrichtung, `second` macht ein weiteres Scheibchen breit.
    """
    calibration = recorded_calibrations()["cam1"]
    spot = np.array((640.0, 360.0))
    back = _rotated(calibration.dart_direction(spot), turn)
    centers = spot + 4.0 * np.arange(front + 1 + rear)[:, None] * back
    widths = np.full(len(centers), 8.0)
    widths[front] = 40
    if second:
        widths[second] = 40
    return len(_shaft_slices(centers, widths, back, calibration))


@pytest.mark.parametrize(
    "front, rear, count",
    [(10, 5, 10), (9, 5, 14), (6, 16, 22), (10, 4, 14), (8, 12, 20)],
    ids=["nur vor der breiten Stelle", "vorn zu kurz", "Rest", "hinten zu wenig", "genug Schaft"],
)
def test_wide_place_ends_only_a_short_shaft(front, rear, count):
    assert _split_by_wide(front, rear) == count


def test_shaft_ends_at_the_first_wide_place():
    assert _split_by_wide(10, 7, second=14) == 10


def test_front_across_dart_direction_does_not_end_the_shaft():
    assert _split_by_wide(10, 5, turn=80) == 15


def _front_and_rear(front: int, rear: int, beside: float):
    """`front` Scheibchen ab der Spitze auf einer Geraden, `rear` weiter hinten daneben."""
    calibration = recorded_calibrations()["cam1"]
    spot = np.array((640.0, 360.0))
    back = calibration.dart_direction(spot)
    across = np.array([-back[1], back[0]])
    along = np.r_[4.0 * np.arange(front), 160 + 4.0 * np.arange(rear)]
    offsets = np.r_[np.zeros(front), np.full(rear, beside)]
    centers = spot + along[:, None] * back + offsets[:, None] * across
    kept = _shaft_slices(centers, np.full(len(centers), 8.0), back, calibration)
    return len(kept)


@pytest.mark.parametrize("beside, count", [(9, 20), (11, 14)], ids=["passt", "widerspricht"])
def test_rear_slices_are_dropped_only_if_they_contradict_the_front(beside, count):
    assert _front_and_rear(14, 6, beside) == count


@pytest.mark.parametrize("front, count", [(10, 16), (11, 11)], ids=["zu wenig vorn", "genug"])
def test_weakly_supported_front_line_drops_nothing(front, count):
    assert _front_and_rear(front, 6, 30) == count


def _square(back: int) -> np.ndarray:
    """Schaft von 200 px, die Spitze bei 0, mit einer breiten Stelle `back` px davor."""
    shaft = [(x, y) for x in range(-200, 1) for y in range(-2, 3)]
    wide = [(x, y) for x in range(-back - 20, -back + 21) for y in range(-30, 31)]
    return np.array(shaft + wide, float)


@pytest.mark.parametrize("back, ahead", [(110, True), (130, False), (180, False)])
def test_wide_places_count_as_flights_only_near_the_tail(back, ahead):
    assert _wide_ahead(_square(back), np.zeros(2), np.array([1.0, 0.0])) == ahead


def test_shaft_without_wide_places_is_not_refitted():
    shaft = np.array([(x, 0) for x in range(-200, 1)], float)

    assert not _wide_ahead(shaft, np.zeros(2), np.array([1.0, 0.0]))


@pytest.mark.parametrize("side, kept", [(37, True), (47, False)])
def test_only_large_areas_are_removed(side, kept):
    mask = np.zeros((100, 100), np.uint8)
    mask[20 : 20 + side, 20 : 20 + side] = 1

    assert _without_wide_areas(mask)[20 + side // 2, 20 + side // 2] == kept


@pytest.mark.parametrize("shift, kept", [(9, True), (11, False)], ids=["ruhig", "bewegt"])
def test_change_beside_a_pushed_dart_is_removed(shift, kept):
    """Ein steckender Dart von 100 px Breite gibt je px Verschiebung 1 % seiner Fläche frei."""
    empty = np.full((200, 300, 3), 128, np.uint8)
    before, after = empty.copy(), empty.copy()
    before[50:150, 100:200] = DART_COLOR
    after[50:150, 100 - shift : 200 - shift] = DART_COLOR
    after[50:150, 200:230] = DART_COLOR  # der neue, direkt daneben
    changed = change_mask(before, after)

    rest = _without_stuck_darts(changed, empty, before, after, np.ones((200, 300), bool))

    # Neben der alten Lage, 4 px breit, fällt nur bei bewegtem Dart mehr weg
    assert rest[100, 203] == kept
    assert rest[100, 204]


def _faint_dart(contrast: int) -> tuple[np.ndarray, np.ndarray]:
    """Bild ohne und mit Balken, der sich nur um `contrast` Grauwerte abhebt."""
    before = np.full((200, 300, 3), 128, np.uint8)
    after = before.copy()
    after[90:100, 50:250] = 128 + contrast
    return before, after


@pytest.mark.parametrize("contrast, seen", [(21, True), (20, False)])
def test_lower_threshold_shows_fainter_changes(contrast, seen):
    before, after = _faint_dart(contrast)

    assert not change_mask(before, after).any()
    assert change_mask(before, after, 20).any() == seen


@pytest.mark.parametrize("channel", [0, 1, 2], ids=["blau", "grün", "rot"])
@pytest.mark.parametrize(("contrast", "seen"), [(28, False), (29, True)])
def test_threshold_applies_to_each_color_channel(channel, contrast, seen):
    before = np.full((200, 300, 3), 100, np.uint8)
    after = before.copy()
    after[90:100, 50:250, channel] += contrast

    assert change_mask(before, after)[95, 150] == seen


@pytest.mark.parametrize(
    ("color", "seen"),
    [
        ((60, 60, 60), False),  # gleichmäßig abgedunkelt
        ((66, 60, 55), False),
        ((80, 60, 50), True),  # zu ungleich
        ((50, 50, 50), True),  # zu dunkel
        ((140, 60, 60), True),  # ein Kanal heller
    ],
)
def test_shadow_is_no_change(color, seen):
    before = np.full((200, 300, 3), 100, np.uint8)
    after = before.copy()
    after[90:100, 50:250] = color

    assert change_mask(before, after).any() == seen


def _pixels(mask: np.ndarray) -> np.ndarray:
    """Spalte und Zeile je gesetztem Pixel, zeilenweise."""
    rows, cols = np.nonzero(mask)
    return np.c_[cols, rows].astype(float)


def test_parts_below_minimum_size_are_dropped():
    mask = np.zeros((100, 200), np.uint8)
    mask[10, 10 : 10 + MIN_PART_PX - 1] = 1
    mask[50, 10 : 10 + MIN_PART_PX] = 1

    (part,) = _parts(mask)

    assert len(part) == MIN_PART_PX and set(part[:, 1]) == {50}


def test_parts_at_the_image_border_keep_their_position():
    mask = np.zeros((100, 200), np.uint8)
    mask[:10, :20] = 1
    mask[-10:, -20:] = 1

    first, second = _parts(mask)

    assert np.array_equal(first, _pixels(mask[:50]))
    assert np.array_equal(second, _pixels(mask[50:]) + (0, 50))


def test_part_inside_the_rectangle_of_another_is_kept_apart():
    ring = np.zeros((100, 200), np.uint8)
    ring[20:80, 20:80] = 1
    ring[30:70, 30:70] = 0
    inner = np.zeros_like(ring)
    inner[40:60, 40:60] = 1

    outer, nested = _parts(ring | inner)

    assert np.array_equal(outer, _pixels(ring))
    assert np.array_equal(nested, _pixels(inner))


def test_lower_threshold_also_removes_faint_stuck_darts():
    empty, stuck = _faint_dart(24)
    after = stuck.copy()
    after[101:111, 50:250] = 152  # der neue, direkt daneben
    disc = np.ones((200, 300), bool)

    rest = _without_stuck_darts(change_mask(empty, after, 20), empty, stuck, after, disc, 20)

    # Der unbewegte alte gilt nicht als frei, neben ihm entfällt nichts
    assert rest[102, 150] and not rest[95, 150]


def test_faint_pushed_dart_is_no_new_dart():
    calibration = recorded_calibrations()["cam1"]
    empty = np.full_like(throw(1, "before")["cam1"], 128)
    center = calibration.project(np.array([(0.0, 0.0)]))[0]
    along = calibration.dart_direction(center)
    across = np.array([-along[1], along[0]])
    before, after = empty.copy(), empty.copy()
    for image, shift in ((before, 0), (after, 4)):
        start = center + shift * across
        ends = [tuple(int(v) for v in (start + f * along).round()) for f in (-100, 100)]
        cv2.line(image, *ends, (152, 152, 152), 14)

    assert find_dart_axis(before, after, calibration, threshold=20) is not None
    assert find_dart_axis(before, after, calibration, empty, 20) is None


def _spot_on(image, center, radius):
    return cv2.circle(image.copy(), tuple(int(v) for v in center.round()), radius, DART_COLOR, -1)


def _flights(image, center, direction):
    """Unförmiger Fleck, dessen Achse in `direction` zeigt."""
    return _bar(image, center - 10 * direction, center + 10 * direction, 45)


@pytest.mark.parametrize("name", CAMERAS)
@pytest.mark.parametrize("distance, tip_at", [(180, 187), (200, 104)], ids=["nah", "fern"])
def test_piece_far_ahead_of_flights_does_not_join(distance, tip_at, name):
    before, calibration, spot, direction = _spot(name)
    flights = spot + 170 * direction
    after = _flights(before, flights, direction)
    after = _bar(after, flights - 75 * direction, flights - 100 * direction, 7)
    after = _spot_on(after, flights - distance * direction, 7)

    _, tip = find_dart_axis(before, after, calibration)

    assert (flights - tip) @ direction == pytest.approx(tip_at, abs=8)


@pytest.mark.parametrize("name", CAMERAS)
def test_larger_piece_behind_flights_does_not_give_the_axis(name):
    before, calibration, spot, direction = _spot(name)
    flights = spot + 80 * direction
    ahead, behind = _rotated(-direction, -20), _rotated(-direction, 25)
    after = _flights(before, flights, direction)
    after = _bar(after, flights + 75 * ahead, flights + 100 * ahead, 7)
    after = _spot_on(after, flights - 200 * behind, 15)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx(flights + 100 * ahead, abs=10)


@pytest.mark.parametrize("name", CAMERAS)
def test_flights_without_shaft_pieces_keep_their_own_axis(name):
    before, calibration, spot, direction = _spot(name)
    own = _rotated(direction, 30)
    after = _bar(before, spot, spot + 45 * own, 45)

    tail, tip = np.array(find_dart_axis(before, after, calibration))

    assert (tail - tip) @ own / np.linalg.norm(tail - tip) > np.cos(np.radians(8))


def _block(x: float, y: float, half: int) -> np.ndarray:
    steps = np.arange(-half, half + 1)
    return np.array([(x + i, y + j) for i in steps for j in steps], float)


@pytest.mark.parametrize("degrees", [-20, 0, 20])
def test_equally_good_directions_give_the_middle_one(degrees):
    """Ein einzelnes Stück liegt in vielen Richtungen nah genug an der Geraden."""
    calibration = recorded_calibrations()["cam1"]
    blob = _block(640, 360, 25)
    expected = -calibration.dart_direction(blob.mean(axis=0))
    piece = _block(*(blob.mean(axis=0) + 100 * _rotated(expected, degrees)), 5)

    _, direction = _with_fragments(blob, [blob, piece], calibration)

    assert direction @ _rotated(expected, degrees) > np.cos(np.radians(2))


@pytest.mark.parametrize(
    "centers",
    [
        np.c_[4.0 * np.arange(5), np.zeros(5)],
        50 * np.array([_rotated(np.array([1.0, 0.0]), d) for d in range(0, 360, 45)]),
    ],
    ids=["zu dicht", "keine Gerade"],
)
def test_all_slices_stay_without_a_reliable_line(centers):
    assert np.array_equal(_consensus(centers), centers)


@pytest.mark.parametrize("name", CAMERAS)
def test_dart_that_is_wide_everywhere_is_still_found(name):
    """Ohne die breiten Flächen bleibt nichts, dann gilt die erste Linie."""
    before, calibration, spot, direction = _spot(name)
    after = _bar(before, spot + 25 * direction, spot + 200 * direction, 46)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx(spot, abs=12)


def test_refit_without_wide_areas_keeps_the_search_range():
    """Der breite Fleck in der Scheibe fällt beim zweiten Anpassen weg, die Weite bleibt."""
    before, after, calibration, end = _dart_above_board(20)
    center = calibration.project(np.array([(0.0, 0.0)]))[0]
    after = _flights(after, center, calibration.dart_direction(center))

    _, tip = find_dart_axis(before, after, calibration)

    assert np.linalg.norm(np.subtract(tip, center)) < 60


def test_axis_follows_barrel_pieces_instead_of_the_larger_flight_edge():
    """Ein steckender Dart verdeckt in cam2 den Schaft, die Spitze ist von Hand abgelesen."""
    folder = Path(__file__).parent / "fixtures" / "real-beside-stuck-3"
    calibration = storage.load_calibrations(folder)["cam2"][1]
    images = (storage.load_images(folder, label)["cam2"] for label in ("before", "after", "empty"))
    before, after, empty = images

    axis = find_dart_axis(before, after, calibration, empty)

    start, end, tip = calibration.unproject(np.array([*axis, (732.0, 423.0)]))
    (dx, dy), (x, y) = end - start, tip - start
    assert abs(dx * y - dy * x) / np.hypot(dx, dy) < 3


@pytest.mark.parametrize("name", CAMERAS)
@pytest.mark.parametrize(
    "slant, starts, turn, follows",
    [
        (-30, (5, 70), 0, True),
        (-30, (5, 70), 45, False),
        (-30, (5,), 0, False),
        (-30, (5, 240), 0, False),
        (0, (5, 70), 0, False),
    ],
    ids=["Barrel", "Stücke quer", "nur ein Stück", "eins davon dahinter", "Rand gerade"],
)
def test_pieces_beside_the_line_of_a_blob_give_the_axis_only_if_it_is_slanted(
    slant, starts, turn, follows, name
):
    """Etwa der Rand der Flights und Stücke vom Barrel neben seiner Linie."""
    before, calibration, spot, direction = _spot(name)
    # Näher an die Kamera, damit auch ein Stück hinter dem Rand noch auf der Scheibe liegt
    origin = spot - 80 * direction
    center = origin + 170 * direction + 32 * np.array([-direction[1], direction[0]])
    half = 50 * _rotated(direction, slant)
    edge = _bar(before, center - half, center + half, 22)
    after = edge
    piece = 40 * _rotated(direction, turn)
    for start in starts:
        middle = origin + (start + 20) * direction
        after = _bar(after, middle - piece / 2, middle + piece / 2, 8)

    _, tip = find_dart_axis(before, after, calibration)

    # Sonst bleibt es bei der Achse, die der Rand allein gibt
    expected = origin + 5 * direction if follows else find_dart_axis(before, edge, calibration)[1]
    assert tip == pytest.approx(expected, abs=10)
