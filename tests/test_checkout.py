import pytest

from finn_gewinnt.domain.checkout import suggest_checkout

BOGEY_RESTS = (159, 162, 163, 165, 166, 168, 169)
FINISHABLE_RESTS = tuple(rest for rest in range(2, 171) if rest not in BOGEY_RESTS)


def labels(rest, darts=3):
    way = suggest_checkout(rest, darts)
    return way and " ".join(field.label for field in way)


@pytest.mark.parametrize("darts", (1, 2, 3))
def test_every_suggestion_adds_up_and_ends_on_a_double(darts):
    for rest in range(2, 171):
        way = suggest_checkout(rest, darts)
        if way:
            assert len(way) <= darts
            assert sum(field.points for field in way) == rest
            assert way[-1].label.startswith("D") or way[-1].label == "BULL"


def test_suggests_a_way_for_every_finishable_rest():
    assert all(suggest_checkout(rest, 3) for rest in FINISHABLE_RESTS)


def test_suggests_a_single_dart_exactly_for_doubles_and_bull():
    assert [rest for rest in range(2, 171) if suggest_checkout(rest, 1)] == [*range(2, 41, 2), 50]


def test_suggests_a_way_with_two_darts_exactly_where_one_exists():
    doubles = {2 * n for n in range(1, 21)} | {50}
    fields = {factor * n for factor in (1, 2, 3) for n in range(1, 21)} | {25, 50}
    reachable = doubles | {field + double for field in fields for double in doubles}

    assert {rest for rest in range(2, 171) if suggest_checkout(rest, 2)} == reachable


@pytest.mark.parametrize("rest", (-1, 0, 1, *BOGEY_RESTS, 171, 501))
def test_suggests_nothing_for_an_unfinishable_rest(rest):
    assert suggest_checkout(rest, 3) is None


@pytest.mark.parametrize(
    ("rest", "darts", "expected"),
    (
        (170, 3, "T20 T20 BULL"),
        (40, 3, "D20"),
        (100, 2, "T20 D20"),
        (100, 1, None),
        (50, 1, "BULL"),
        # möglichst wenige Darts
        (32, 3, "D16"),
        # bevorzugtes Double
        (52, 3, "12 D20"),
        (60, 2, "20 D20"),
        (90, 2, "T18 D18"),
        # kein Triple unter 10 und keine kleine Zahl zum Stellen
        (41, 2, "9 D16"),
        (61, 2, "T15 D8"),
        (63, 2, "T13 D12"),
        (64, 2, "T16 D8"),
        # von drei Darts stellt der erste mit T20 oder T19
        (99, 3, "T19 10 D16"),
        (121, 3, "T20 T15 D8"),
        # im Bereich der Doubles stellt auch eine kleine Zahl
        (3, 2, "1 D1"),
        (11, 2, "3 D4"),
        (37, 2, "5 D16"),
    ),
)
def test_suggests_the_usual_way(rest, darts, expected):
    assert labels(rest, darts) == expected


@pytest.mark.parametrize(
    "rest, darts, expected",
    [
        (1, 3, "1"),
        (10, 1, "10"),
        (40, 3, "D20"),
        (57, 1, "T19"),
        (71, 3, "T20 11"),
        (180, 3, "T20 T20 T20"),
    ],
)
def test_single_out_suggests_any_field_to_finish(rest, darts, expected):
    way = suggest_checkout(rest, darts, double_out=False)

    assert " ".join(field.label for field in way) == expected


def test_single_out_suggests_nothing_above_the_highest_turn():
    assert suggest_checkout(181, double_out=False) is None
