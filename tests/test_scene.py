"""Ereignisse der Szene aus Bildfolgen der aufgenommenen Würfe."""

import threading

import cv2
import numpy as np
import pytest
from sequence import FIXTURES, FRAME_S, Clock, blacked, bumped, calibrations, hand, throw

from finn_gewinnt import storage
from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.domain.turn import Confidence
from finn_gewinnt.vision.dart_axis import DIFF_THRESHOLD, disc_mask
from finn_gewinnt.vision.scene import (
    ADOPT_S,
    RETRY_DIFF_THRESHOLD,
    DartsPulled,
    NewDart,
    Phase,
    Scene,
    Unrecognized,
    recognize,
)

# So schnell muss der Treffer vorliegen, gemessen ab dem ersten Bild mit Dart
MAX_DELAY_S = 0.5


class Player:
    def __init__(self):
        self.scene, self.clock = Scene(calibrations()), Clock()
        self.events = []

    def show(self, images, seconds=0.6):
        start = self.clock.now
        for frames in self.clock.frames(images, seconds):
            event = self.scene.update(frames)
            if event:
                self.events.append((self.clock.now - start, event))
        return self

    @property
    def fields(self):
        return [
            score_at(e.hit.point).label if e.hit else "unklar"
            for _, e in self.events
            if isinstance(e, NewDart)
        ]

    @property
    def cameras(self):
        """Je Dart die ausgewerteten Kameras."""
        return [e.shot.changed for _, e in self.events if isinstance(e, NewDart)]

    @property
    def pulled(self):
        return sum(isinstance(e, DartsPulled) for _, e in self.events)


@pytest.fixture
def player():
    return Player().show(throw(1, "before"))


@pytest.mark.parametrize(
    ("first", "expected"),
    [(1, ["D20", "D6", "D3"]), (4, ["BULL", "25", "D11"]), (7, ["T20"] * 3), (10, None)],
)
def test_turn_gives_three_hits_then_pull(first, expected):
    numbers = range(first, first + 3)
    empty = throw(first, "before")
    player = Player().show(empty)
    for number in numbers:
        player.show(hand(throw(number, "before")), 0.5).show(throw(number, "after"))
    player.show(hand(throw(first + 2, "after")), 0.5).show(empty)

    assert player.fields == (expected or ["14", "T11", "D15"])
    assert player.pulled == 1
    assert isinstance(player.events[-1][1], DartsPulled)


def test_hit_is_reported_quickly(player):
    player.show(throw(1, "after"))

    delay, _ = player.events[0]
    assert delay <= MAX_DELAY_S


def test_darts_pulled_one_by_one_are_no_hits(player):
    for number in (1, 2):
        player.show(throw(number, "after"))
    player.show(hand(throw(2, "after")), 0.5).show(throw(1, "after"))
    player.show(hand(throw(1, "after")), 0.5).show(throw(1, "before"))

    assert player.fields == ["D20", "D6"]
    assert player.pulled == 1


def test_slow_brightness_change_is_no_hit(player):
    empty = throw(1, "before")
    for factor in np.linspace(1.0, 1.6, 120):
        player.show({n: cv2.convertScaleAbs(i, alpha=factor) for n, i in empty.items()}, FRAME_S)
    player.show({n: cv2.convertScaleAbs(i, alpha=1.6) for n, i in empty.items()})

    assert player.events == []


def test_hand_in_front_of_board_is_no_hit(player):
    empty = throw(1, "before")

    player.show(hand(empty), 2.0)
    assert player.scene.phase is Phase.HAND
    player.show(empty)

    assert player.events == []


def test_resting_large_change_is_adopted(player):
    changed = hand(throw(1, "before"))

    player.show(changed, ADOPT_S + 1)

    assert player.scene.phase is Phase.QUIET
    assert player.events == []


def test_movement_outside_board_is_no_hit(player):
    empty = throw(1, "before")
    moved = {}
    for name, calibration in calibrations().items():
        outside = ~disc_mask(calibration, board.BOARD_RADIUS)
        noise = np.random.default_rng(1).integers(0, 255, empty[name].shape, np.uint8)
        moved[name] = np.where(outside[..., None], noise, empty[name])

    player.show(moved, FRAME_S)
    assert player.scene.phase is Phase.QUIET
    player.show(moved)

    assert player.events == []


def test_next_turn_with_darts_still_stuck(player):
    player.show(throw(1, "after"))

    player.scene.next_turn()
    player.show(throw(2, "after")).show(throw(1, "before"))

    assert player.fields == ["D20", "D6"]
    assert player.pulled == 1


def brighter(images, factor):
    return {n: cv2.convertScaleAbs(i, alpha=factor) for n, i in images.items()}


def test_dart_seen_by_one_camera_is_unclear():
    empty = throw(2, "before")

    player = Player().show(empty)
    player.show({**empty, "cam1": throw(2, "after")["cam1"]}).show(empty)

    assert player.fields == ["unklar"]
    assert player.pulled == 1


def test_dart_after_resting_hand_is_counted(player):
    empty = throw(1, "before")

    player.show(hand(empty), ADOPT_S + 1).show(empty)
    player.show(throw(1, "after")).show(empty)

    assert player.fields == ["D20"]
    assert player.pulled == 1


def test_pull_is_seen_after_light_changed_with_darts_in_board(player):
    stuck = throw(1, "after")
    player.show(stuck)

    for factor in np.linspace(1.0, 1.3, 60):
        player.show(brighter(stuck, factor), FRAME_S)
    player.show(brighter(stuck, 1.3)).show(brighter(throw(1, "before"), 1.3))

    assert player.fields == ["D20"]
    assert player.pulled == 1


def test_next_turn_with_hand_in_view(player):
    empty = throw(1, "before")
    player.show(hand(empty))

    player.scene.next_turn()
    player.show(empty).show(throw(1, "after"))

    assert player.fields == ["D20"]


def test_camera_without_change_inside_board_is_still_evaluated():
    empty = throw(1, "before")
    after = {**throw(1, "after"), "cam3": empty["cam3"]}

    player = Player().show(empty).show(after)

    assert player.events[0][1].shot.changed == ("cam1", "cam2", "cam3")


def test_moved_camera_is_not_evaluated():
    def shifted(images):
        return {**images, "cam3": np.roll(images["cam3"], 10, axis=1)}

    empty = throw(1, "before")
    player = Player()
    player.scene = Scene(calibrations(), empty)

    player.show(shifted(empty)).show(shifted(throw(1, "after")))

    assert player.scene.moved == {"cam3"}
    assert player.events[0][1].shot.changed == ("cam1", "cam2")


ALL = ("cam1", "cam2", "cam3")


@pytest.mark.parametrize("from_start", [False, True], ids=["im Lauf", "ab dem ersten Bild"])
def test_black_camera_is_not_evaluated(from_start):
    empty = throw(1, "before")
    player = Player()
    player.scene = Scene(calibrations(), empty)
    if not from_start:
        player.show(empty)

    player.show(blacked(empty, "cam3"))
    assert player.scene.black == {"cam3"}
    assert player.scene.moved == set()
    player.show(blacked(throw(1, "after"), "cam3"))

    assert player.fields == ["D20"]
    assert player.cameras == [("cam1", "cam2")]


def test_black_is_known_with_the_first_frame():
    player = Player()

    player.show(blacked(throw(1, "before"), "cam2"), FRAME_S)

    assert player.scene.black == {"cam2"}


def test_returned_camera_waits_for_the_pull(player):
    empty = throw(1, "before")
    player.show(blacked(empty, "cam3")).show(blacked(throw(1, "after"), "cam3"))

    player.show(throw(1, "after"))
    assert player.scene.black == set()
    assert player.scene.phase is Phase.QUIET
    player.show(throw(2, "after")).show(empty).show(throw(1, "after"))

    assert player.fields == ["D20", "D6", "D20"]
    assert player.cameras == [("cam1", "cam2")] * 2 + [ALL]
    assert player.pulled == 1


@pytest.mark.parametrize("from_start", [False, True], ids=["im Lauf", "ab dem ersten Bild"])
def test_returned_camera_counts_again_on_an_empty_board(from_start):
    empty = throw(1, "before")
    player = Player()
    if not from_start:
        player.show(empty)

    player.show(blacked(empty, "cam3")).show(empty)
    player.show(throw(1, "after")).show(empty)

    assert player.fields == ["D20"]
    assert player.cameras == [ALL]
    assert player.pulled == 1


def test_next_turn_takes_the_returned_camera_back(player):
    empty = throw(1, "before")
    player.show(blacked(empty, "cam3")).show(blacked(throw(1, "after"), "cam3"))
    player.show(throw(1, "after"))

    player.scene.next_turn()
    player.show(throw(2, "after"))

    assert player.cameras == [("cam1", "cam2"), ALL]


@pytest.mark.parametrize("from_start", [False, True], ids=["im Lauf", "ab dem ersten Bild"])
def test_one_usable_camera_gives_no_hit(from_start):
    empty = throw(1, "before")
    player = Player()
    if not from_start:
        player.show(empty)

    player.show(blacked(empty, "cam2", "cam3"))
    player.show(blacked(throw(1, "after"), "cam2", "cam3"))
    player.show(blacked(empty, "cam2", "cam3"))
    assert player.events == []
    player.show(empty).show(throw(1, "after"))

    assert player.cameras == [ALL]


def test_cameras_returning_to_a_dart_wait_until_it_is_pulled(player):
    empty = throw(1, "before")
    player.show(blacked(empty, "cam2", "cam3"))
    player.show(blacked(throw(1, "after"), "cam2", "cam3"))

    player.show(throw(1, "after")).show(empty)
    assert player.events == []
    player.show(throw(1, "after"))

    assert player.cameras == [ALL]


def test_all_cameras_black_and_back(player):
    empty = throw(1, "before")

    player.show(blacked(empty, *ALL)).show(empty).show(throw(1, "after"))

    assert player.cameras == [ALL]


@pytest.mark.parametrize("next_turn_first", [False, True], ids=["davor", "danach"])
def test_pull_is_recognized_after_next_turn_with_returned_camera(player, next_turn_first):
    empty = throw(1, "before")
    player.show(blacked(empty, "cam3"))
    for number in (1, 2):
        player.show(blacked(throw(number, "after"), "cam3"))

    if next_turn_first:
        player.scene.next_turn()
    player.show(throw(2, "after"))
    if not next_turn_first:
        player.scene.next_turn()
    player.show(empty).show(throw(1, "after")).show(empty)

    assert player.fields == ["D20", "D6", "D20"]
    assert player.cameras == [("cam1", "cam2")] * 2 + [ALL]
    assert player.pulled == 1


def test_dart_thrown_while_all_cameras_are_black_is_not_the_empty_board(player):
    empty = throw(1, "before")
    player.show(blacked(empty, *ALL))

    player.show(throw(1, "after")).show(empty)
    assert player.events == []
    player.show(throw(1, "after")).show(empty)

    assert player.cameras == [ALL]
    assert player.pulled == 1


@pytest.mark.parametrize(
    ("first", "number", "expected"), [(1, 2, "D6"), (7, 8, "T20"), (7, 9, "T20"), (10, 11, "T11")]
)
def test_new_dart_counts_although_it_bumps_a_stuck_one(first, number, expected):
    empty, stuck = throw(first, "before"), throw(number, "before")
    player = Player().show(empty)
    for earlier in range(first, number):
        player.show(throw(earlier, "after"))

    player.show(bumped(throw(number, "after"), empty, stuck))

    assert player.fields[-1] == expected


def test_bump_is_ignored_after_light_changed_with_darts_in_board(player):
    empty, stuck = throw(1, "before"), throw(2, "before")
    player.show(stuck)
    for factor in np.linspace(1.0, 1.3, 60):
        player.show(brighter(stuck, factor), FRAME_S)

    player.show(brighter(bumped(throw(2, "after"), empty, stuck), 1.3))

    assert player.fields == ["D20", "D6"]


def board_line(calibration, degrees):
    """Dartachse im Bild, deren Spitzenende in der T20 liegt."""
    angle = np.radians(degrees)
    way = np.array((np.cos(angle), np.sin(angle)))
    tip = np.array((0.0, 102.0))
    tail, tip = calibration.project(np.array([tip + 40 * way, tip]))
    return tuple(tail), tuple(tip)


def recognize_with(monkeypatch, plain, retried=()):
    """`recognize` mit vorgegebenen Achsen je Kamera beim ersten und zweiten Versuch."""
    cameras = calibrations()
    degrees = {"cam1": 20, "cam2": 80, "cam3": 140}
    names = {id(c): n for n, c in cameras.items()}
    calls = []

    def find(before, after, calibration, empty, threshold=DIFF_THRESHOLD):
        name = names[id(calibration)]
        calls.append((name, threshold))
        seen = plain if threshold == DIFF_THRESHOLD else retried
        return board_line(calibration, degrees[name]) if name in seen else None

    monkeypatch.setattr("finn_gewinnt.vision.scene.find_dart_axis", find)
    images = dict.fromkeys(cameras)
    return recognize(images, images, None, cameras, list(cameras)), calls


def test_only_cameras_without_axis_are_searched_again(monkeypatch):
    found, calls = recognize_with(monkeypatch, ["cam1", "cam3"], ["cam2"])

    assert [c for c in calls if c[1] != DIFF_THRESHOLD] == [("cam2", RETRY_DIFF_THRESHOLD)]
    assert list(found.axes) == ["cam1", "cam2", "cam3"]
    assert (score_at(found.hit.point).label, found.hit.cameras) == ("T20", 3)


def test_hit_from_a_second_search_is_never_sure(monkeypatch):
    plain, _ = recognize_with(monkeypatch, ["cam1", "cam2", "cam3"])
    assert plain.hit.confidence == Confidence.SURE

    found, _ = recognize_with(monkeypatch, ["cam1", "cam3"], ["cam2"])

    assert found.hit.confidence == Confidence.CLOSE


def test_three_axes_are_not_searched_again(monkeypatch):
    _, calls = recognize_with(monkeypatch, ["cam1", "cam2", "cam3"])

    assert {threshold for _, threshold in calls} == {DIFF_THRESHOLD}


@pytest.mark.parametrize(
    ("plain", "retried", "cameras"),
    [(["cam1", "cam2"], [], 2), ([], ["cam3"], 0), (["cam1"], [], 0)],
    ids=["Treffer bleibt", "nur eine neue Achse", "nichts Neues"],
)
def test_second_search_without_a_hit_changes_nothing(monkeypatch, plain, retried, cameras):
    found, _ = recognize_with(monkeypatch, plain, retried)

    assert list(found.axes) == plain
    assert (found.hit.cameras if found.hit else 0) == cameras


def recognize_each(monkeypatch, threshold, search):
    """`recognize`, dessen Versuch mit `threshold` je Kamera `search` ausführt."""
    cameras = calibrations()
    names = {id(c): n for n, c in cameras.items()}

    def find(before, after, calibration, empty, current=DIFF_THRESHOLD):
        return search(names[id(calibration)], calibration) if current == threshold else None

    monkeypatch.setattr("finn_gewinnt.vision.scene.find_dart_axis", find)
    images = dict.fromkeys(cameras)
    return recognize(images, images, None, cameras, list(cameras))


BOTH_SEARCHES = pytest.mark.parametrize(
    "threshold", [DIFF_THRESHOLD, RETRY_DIFF_THRESHOLD], ids=["erster Versuch", "zweiter"]
)


@BOTH_SEARCHES
def test_axes_keep_camera_order_although_the_first_camera_finishes_last(monkeypatch, threshold):
    done = {name: threading.Event() for name in ("cam2", "cam3")}

    def search(name, calibration):
        if name == "cam1":
            # Nur nebeneinander möglich: nacheinander käme hier keine Antwort
            assert all(event.wait(timeout=5) for event in done.values())
        else:
            done[name].set()
        return board_line(calibration, {"cam1": 20, "cam2": 80, "cam3": 140}[name])

    found = recognize_each(monkeypatch, threshold, search)

    assert list(found.axes) == ["cam1", "cam2", "cam3"]


@BOTH_SEARCHES
def test_error_while_searching_a_camera_reaches_the_caller(monkeypatch, threshold):
    def search(name, calibration):
        if name == "cam2":
            raise RuntimeError("Suche gescheitert")

    with pytest.raises(RuntimeError, match="Suche gescheitert"):
        recognize_each(monkeypatch, threshold, search)


def faint_darts(contrast):
    """Graue Bilder ohne und mit Dart in der T20, der sich nur um `contrast` Grauwerte abhebt."""
    before, after = {}, {}
    for name, calibration in calibrations().items():
        width, height = calibration.size
        before[name] = np.full((height, width, 3), 128, np.uint8)
        tip = calibration.project(np.array([(0.0, 102.0)]))[0]
        tail = tip + 120 * calibration.dart_direction(tip)
        ends = [tuple(int(v) for v in point.round()) for point in (tip, tail)]
        after[name] = cv2.line(before[name].copy(), *ends, (128 + contrast,) * 3, 10)
    return before, after


@pytest.mark.parametrize(("contrast", "found"), [(21, "T20"), (20, None)])
def test_second_search_sees_changes_above_20_grey_values(contrast, found):
    """Der Wert ist an den Testsätzen gemessen, siehe docs/genauigkeit.md."""
    before, after = faint_darts(contrast)
    cameras = calibrations()

    hit = recognize(before, after, before, cameras, list(cameras)).hit

    assert (hit and score_at(hit.point).label) == found


def moved_only():
    """Echte Aufnahme: ein Abpraller hat den steckenden Dart gedreht, kein neuer steckt."""
    folder = FIXTURES / "real-moved-only-1"
    _, (dart,) = storage.load_turn(folder)
    saved = storage.load_calibrations(folder)
    images = [storage.load_images(folder, label) for label in (dart.before, dart.after, dart.empty)]
    return {name: c for name, (_, c) in saved.items()}, images, dart.changed


def test_stuck_dart_that_only_moved_gives_no_axes():
    cameras, images, changed = moved_only()

    assert recognize(*images, cameras, changed).axes == {}


def test_moved_stuck_dart_is_unrecognized_and_the_turn_goes_on():
    cameras, (before, after, empty), _ = moved_only()
    scene, clock, events = Scene(cameras), Clock(), []

    for images in (empty, before, after, empty):
        events += [e for f in clock.frames(images) if (e := scene.update(f))]

    assert [type(e) for e in events] == [NewDart, Unrecognized, DartsPulled]


def stuck_and_new():
    """Zwei Darts stecken nacheinander, der zweite in der D6."""
    return throw(2, "before"), throw(2, "after"), throw(1, "before")


def recognized_field(before, after, empty):
    cameras = calibrations()
    hit = recognize(before, after, empty, cameras, list(cameras)).hit
    return hit and score_at(hit.point).label


@pytest.mark.parametrize("shift", [60, 120])
def test_movement_beside_the_board_does_not_hide_a_new_dart(shift):
    before, after, empty = stuck_and_new()
    outside = ~disc_mask(calibrations()["cam1"], board.BOARD_RADIUS + 15)

    def with_object(image, left):
        block = np.zeros(outside.shape, bool)
        block[:, left : left + 260] = True
        result = image.copy()
        result[block & outside] = (200, 60, 160)
        return result

    before = before | {"cam1": with_object(before["cam1"], 0)}
    after = after | {"cam1": with_object(after["cam1"], shift)}

    assert recognized_field(before, after, empty) == "D6"


def test_tiny_change_does_not_hide_a_faint_dart():
    empty, after = faint_darts(23)
    camera = calibrations()["cam1"]
    spot = tuple(int(v) for v in camera.project(np.array([(0.0, -100.0)]))[0])
    before = empty | {"cam1": cv2.circle(empty["cam1"].copy(), spot, 4, (0, 255, 0), -1)}

    assert recognized_field(before, after, empty) == "T20"


def test_camera_turning_black_does_not_hide_a_new_dart():
    before, after, empty = stuck_and_new()

    after = after | {"cam3": np.zeros_like(after["cam3"])}

    assert recognized_field(before, after, empty) == "D6"
