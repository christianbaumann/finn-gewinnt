import json

import pytest
from fastapi.testclient import TestClient
from sequence import Clock, bumped, calibrations, throw

from finn_gewinnt import accuracy, storage
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import CameraReadError, RecordingError
from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, polar, score_at
from finn_gewinnt.vision.scene import recognize
from finn_gewinnt.web import session as session_module
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession


class Source:
    def __init__(self):
        self.clock, self.queue = Clock(), []

    def read(self):
        return self.queue.pop(0)


@pytest.fixture
def source():
    return Source()


@pytest.fixture
def session(source, turns):
    return make_session(source, turns)


@pytest.fixture
def turns(tmp_path):
    return tmp_path / "turns"


def make_session(source, turns):
    ids = {name: f"id-{name}" for name in calibrations()}
    return LiveSession(source, calibrations(), turns, ids)


@pytest.fixture
def client(session):
    return TestClient(create_live_app(session), base_url="http://localhost")


def play(session, source, *images):
    for image_set in images:
        source.queue = list(source.clock.frames(image_set))
        while source.queue:
            session.step()


def test_shows_turn_and_starts_next_after_pull(client, session, source):
    assert client.get("/api/frames/cam1.jpg").status_code == 404

    play(session, source, *(throw(n, "before") for n in (1, 2, 3)), throw(3, "after"))
    state = client.get("/api/state").json()

    assert [d["field"] for d in state["darts"]] == ["D20", "D6", "D3"]
    assert state["total"] == 58
    assert client.get("/api/frames/cam1.jpg").status_code == 200

    play(session, source, throw(1, "before"))
    state = client.get("/api/state").json()

    assert state == {**state, "turn": 2, "total": 0, "darts": []}


def test_next_button_starts_new_turn(client, session, source):
    play(session, source, throw(1, "before"), throw(1, "after"))

    state = client.post("/api/next", json={}).json()

    assert (state["turn"], state["darts"]) == (2, [])
    assert client.post("/api/next").status_code == 422


def test_camera_failure_is_shown(session, monkeypatch):
    def fail():
        session._stopped.set()
        raise CameraReadError("cam1 liefert keine Bilder mehr.")

    monkeypatch.setattr(session, "step", fail)
    monkeypatch.setattr(session_module, "RETRY_S", 0)
    session.start()
    session.stop()

    assert session.snapshot()["error"] == "cam1 liefert keine Bilder mehr."


def test_serves_live_page(client):
    assert "Nächste Aufnahme" in client.get("/").text
    assert client.get("/api/board").json()["cameras"] == ["cam1", "cam2", "cam3"]


D20 = [0, 165]
BULL = [0, 0]


def put(client, path, position, turn=1):
    return client.post(path, json={"turn": turn, "position": position})


def confirm(client):
    assert client.post("/api/confirm", json={"turn": 1}).status_code == 200


def saved(turns):
    (folder,) = turns.iterdir()
    return folder, json.loads((folder / "meta.json").read_text(encoding="utf-8"))


def test_correction_and_bounce_update_the_turn(client, session, source):
    play(session, source, throw(1, "before"), throw(1, "after"))

    state = put(client, "/api/darts/0", BULL).json()
    assert (state["darts"][0]["field"], state["darts"][0]["confidence"], state["total"]) == (
        "BULL",
        "korrigiert",
        50,
    )

    state = put(client, "/api/darts", None).json()
    assert [(d["field"], d["points"]) for d in state["darts"]] == [("BULL", 50), ("0", 0)]
    assert state["total"] == 50

    state = client.delete("/api/darts/1?turn=1").json()
    assert len(state["darts"]) == 1


def test_no_more_than_three_darts(client, session, source):
    play(session, source, throw(1, "before"))
    for _ in range(3):
        assert put(client, "/api/darts", D20).status_code == 200

    response = put(client, "/api/darts", D20)
    assert response.status_code == 409
    assert "Mehr als 3" in response.json()["detail"]
    play(session, source, throw(1, "after"))
    assert client.get("/api/state").json()["total"] == 120


def test_rejects_unknown_dart_ended_turn_and_invalid_position(client):
    assert put(client, "/api/darts/0", D20).status_code == 404
    assert put(client, "/api/darts", D20, turn=2).status_code == 409
    assert client.delete("/api/darts/0?turn=2").status_code == 409
    assert put(client, "/api/darts", [1]).status_code == 422


def test_saved_turn_replays_to_the_recognized_result(client, session, source, turns):
    play(session, source, *(throw(n, "before") for n in (1, 2, 3)), throw(3, "after"))
    put(client, "/api/darts/0", BULL)
    assert not turns.exists()

    confirm(client)

    folder, meta = saved(turns)
    assert meta["verified"]
    assert meta["darts"][0]["recognized"]["field"] == "D20"
    assert meta["darts"][0]["confirmed"]["field"] == "BULL"
    assert not any(any(camera["crop_offset"]) for camera in meta["cameras"].values())
    matrices = {n: c for n, (_, c) in storage.load_calibrations(folder).items()}
    for entry in meta["darts"]:
        before, after, empty = (
            {f.camera: f.image for f in ReplaySource(folder, entry[key]).read().frames}
            for key in ("before", "after", "empty")
        )
        hit = recognize(before, after, empty, matrices, entry["changed"]).hit
        assert score_at(hit.point).label == entry["recognized"]["field"]
        assert [hit.point.x, hit.point.y] == pytest.approx(
            entry["recognized"]["position"], abs=0.01
        )


def test_change_after_confirm_revokes_it_and_keeps_removed_dart(client, session, source, turns):
    play(session, source, throw(1, "before"), throw(1, "after"))
    confirm(client)

    state = client.delete("/api/darts/0?turn=1").json()

    meta = saved(turns)[1]
    assert not state["verified"]
    assert state["confirmable"]
    assert not meta["verified"]
    assert meta["darts"][0]["recognized"]["field"] == "D20"
    assert meta["darts"][0]["confirmed"] is None

    confirm(client)
    assert saved(turns)[1]["verified"]


def test_hand_added_dart_gets_images_of_the_unrecognized_change(
    client, session, source, turns, monkeypatch
):
    play(session, source, throw(1, "before"))
    monkeypatch.setattr("finn_gewinnt.vision.scene.find_dart_axis", lambda *args: None)
    play(session, source, throw(1, "after"))
    assert client.get("/api/state").json()["darts"] == []

    put(client, "/api/darts", D20)
    confirm(client)

    folder, meta = saved(turns)
    assert meta["darts"][0]["recognized"] is None
    assert ReplaySource(folder, meta["darts"][0]["after"]).read().frames


@pytest.fixture
def blind(monkeypatch):
    """Die Erkennung findet keine Dartachse."""
    monkeypatch.setattr("finn_gewinnt.vision.scene.find_dart_axis", lambda *args: None)


def test_pull_ends_turn_with_only_hand_added_darts(client, session, source, blind):
    play(session, source, throw(1, "before"), throw(1, "after"))
    put(client, "/api/darts", D20)

    play(session, source, throw(1, "before"))

    assert client.get("/api/state").json()["turn"] == 2


def test_deleted_hand_dart_returns_its_images(client, session, source, turns, blind):
    play(session, source, throw(1, "before"), throw(1, "after"))
    put(client, "/api/darts", BULL)
    client.delete("/api/darts/0?turn=1")

    put(client, "/api/darts", D20)
    confirm(client)

    assert saved(turns)[1]["darts"][0]["after"]


def test_failed_revocation_allows_confirming_again(client, session, source, turns, monkeypatch):
    play(session, source, throw(1, "before"), throw(1, "after"))
    confirm(client)

    def fail(*args):
        raise RecordingError("Platte voll.")

    monkeypatch.setattr(storage, "save_turn", fail)

    assert put(client, "/api/darts/0", BULL).status_code == 500
    assert not client.get("/api/state").json()["verified"]


def test_confirmed_turn_is_evaluated(session, source, turns):
    play(session, source, throw(1, "before"), throw(1, "after"))
    session.confirm(1)

    evaluation = accuracy.evaluate(turns)

    assert (evaluation.right, len(evaluation.throws)) == (1, 1)


def test_turn_started_with_stuck_darts_is_evaluated_like_live(session, source, turns):
    empty, stuck = throw(7, "before"), throw(8, "before")
    play(session, source, empty, throw(7, "after"))
    session.next_turn()
    play(session, source, throw(8, "after"), bumped(throw(9, "after"), empty, stuck))
    live = [dart["field"] for dart in session.snapshot()["darts"]]
    session.confirm(2)

    assert len(live) == 2
    assert [throw_.found for throw_ in accuracy.evaluate(turns).throws] == live


def hit(number, radius):
    point = polar(radius, SECTORS.index(number) * SECTOR_DEGREES)
    return [point.x, point.y]


T20, T19, D12 = hit(20, 102), hit(19, 102), hit(12, 165)
MAXIMUM = (T20, T20, T20)


def start(client, *players, legs=1, play_on=False):
    body = {"players": players, "legs_to_win": legs, "play_on": play_on}
    return client.post("/api/game", json=body)


def enter(client, *positions):
    """Von Hand in die laufende Aufnahme."""
    turn = client.get("/api/state").json()["turn"]
    for position in positions:
        state = put(client, "/api/darts", position, turn).json()
    return state


def take(client, *positions):
    """Eine Aufnahme von Hand, gewertet mit "Nächste Aufnahme"."""
    if positions:
        enter(client, *positions)
    return client.post("/api/next", json={}).json()


def rests(state):
    return [player["rest"] for player in state["game"]["players"]]


def test_without_a_game_the_state_has_none(client):
    assert client.get("/api/state").json()["game"] is None


def test_pulling_the_darts_scores_the_turn_and_passes_on(client, session, source):
    play(session, source, throw(1, "before"))
    game = start(client, "Anna", "Ben").json()["game"]
    assert (game["thrower"], game["lead"], game["checkout"]) == ("Anna", 0, None)

    play(session, source, *(throw(n, "before") for n in (2, 3)), throw(3, "after"))
    state = client.get("/api/state").json()

    assert (state["game"]["thrower"], rests(state)) == ("Anna", [443, 501])
    assert state["game"]["players"][0]["last_turn"] is None

    play(session, source, throw(1, "before"))
    state = client.get("/api/state").json()

    assert (state["game"]["thrower"], rests(state), state["darts"]) == ("Ben", [443, 501], [])
    assert state["game"]["players"][0]["last_turn"] == 58
    assert state["game"]["players"][0]["average"] == 58
    assert state["game"]["lead"] == -58


def test_next_without_a_dart_scores_zero(client):
    start(client, "Anna", "Ben")
    before = client.get("/api/state").json()["turn"]

    state = take(client)

    assert (state["game"]["thrower"], state["turn"]) == ("Ben", before + 1)
    assert state["game"]["players"][0]["last_turn"] == 0
    assert put(client, "/api/darts", T20, before).status_code == 409


def test_pull_without_a_dart_keeps_the_thrower(client, session, source):
    play(session, source, throw(1, "before"))
    start(client, "Anna", "Ben")
    play(session, source, throw(1, "after"))
    turn = client.get("/api/state").json()["turn"]
    client.delete(f"/api/darts/0?turn={turn}")

    play(session, source, throw(1, "before"))
    state = client.get("/api/state").json()

    assert (state["game"]["thrower"], state["turn"]) == ("Anna", turn)
    assert state["game"]["players"][0]["last_turn"] is None


def test_checkout_and_correction_follow_every_dart(client):
    start(client, "Anna", "Ben")
    for _ in range(2):
        take(client, *MAXIMUM)
        state = take(client)
    assert state["game"]["checkout"] == ["T20", "T15", "D18"]

    assert enter(client, T20)["game"]["checkout"] == ["T15", "D18"]
    assert enter(client, T19)["game"]["checkout"] == ["D12"]
    state = enter(client, D12)
    assert (state["game"]["finish"], state["game"]["winner"]) == (True, "Anna")
    assert (rests(state)[0], state["game"]["checkout"]) == (0, None)

    state = put(client, "/api/darts/2", T20, state["turn"]).json()
    game = state["game"]
    assert (game["bust"], game["finish"], game["winner"]) == (True, False, None)
    assert (rests(state)[0], game["checkout"]) == (141, None)


def test_finished_game_names_the_winner_and_counts_no_more(client):
    start(client, "Anna")
    take(client, *MAXIMUM)
    take(client, *MAXIMUM)
    state = take(client, T20, T19, D12)

    game = state["game"]
    assert (game["over"], game["winner"], game["thrower"], game["lead"]) == (
        True,
        "Anna",
        None,
        None,
    )

    state = take(client, *MAXIMUM)

    assert state["game"] == game


def test_result_appears_once_the_last_finish_is_scored(client):
    start(client, "Anna", "Ben")
    take(client, *MAXIMUM)
    take(client)
    take(client, *MAXIMUM)
    take(client)
    game = enter(client, T20, T19, D12)["game"]

    # Vor dem Werten ändert eine Korrektur auch das Finish noch
    assert (game["over"], game["result"]) == (True, None)

    result = take(client)["game"]["result"]

    assert result["ranked"]
    assert [player["name"] for player in result["players"]] == ["Anna", "Ben"]
    assert result["players"][0] == {
        "name": "Anna",
        "average": pytest.approx(501 / 9 * 3),
        "leg_averages": [pytest.approx(501 / 9 * 3)],
        "highest_turn": 180,
        "tons": 0,
        "high_tons": 1,
        "maximums": 2,
        "highest_finish": 141,
        "double_rate": 1,
    }
    assert result["players"][1]["double_rate"] is None


def test_single_player_gets_a_result_without_ranking(client):
    start(client, "Anna")
    take(client, *MAXIMUM)
    take(client, *MAXIMUM)

    assert take(client, T20, T19, D12)["game"]["result"]["ranked"] is False


def test_state_names_the_settings_for_a_rematch(client):
    game = start(client, "Anna", "Ben", "Caro", play_on=True).json()["game"]

    assert (game["legs_to_win"], game["play_on"]) == (1, True)


def test_ending_the_game_keeps_the_turn(client):
    start(client, "Anna")
    enter(client, T20)

    state = client.delete("/api/game").json()

    assert state["game"] is None
    assert len(state["darts"]) == 1


def test_game_starts_with_a_new_turn(client, session, source):
    play(session, source, throw(1, "before"), throw(1, "after"))

    state = start(client, "Anna", "Ben").json()

    assert (state["darts"], rests(state)) == ([], [501, 501])

    play(session, source, throw(1, "before"))
    assert client.get("/api/state").json()["game"]["thrower"] == "Anna"


@pytest.mark.parametrize(
    ("players", "legs", "play_on", "message"),
    [
        ((), 1, False, "1 bis 4 Spieler"),
        (("Anna", "Anna"), 1, False, "nur einmal"),
        (("Anna", " "), 1, False, "braucht einen Namen"),
        (("Anna",), 0, False, "mindestens 1 Gewinn-Leg"),
        (("Anna", "Ben"), 1, True, "ab 3 Spielern"),
    ],
)
def test_invalid_settings_are_explained(client, players, legs, play_on, message):
    response = start(client, *players, legs=legs, play_on=play_on)

    assert response.status_code == 422
    assert message in response.json()["detail"]
    assert client.get("/api/state").json()["game"] is None


def test_recalibration_scores_the_open_turn(client, session):
    start(client, "Anna", "Ben")
    enter(client, T20)

    session.recalibrate(calibrations(), {})

    state = session.snapshot()
    assert (state["game"]["thrower"], rests(state)) == ("Ben", [441, 501])
