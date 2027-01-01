import json
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from sequence import Clock, blacked, bumped, calibrations, throw

from finn_gewinnt import accuracy, storage
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import CameraReadError, RecordingError
from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, BoardPoint, polar, score_at
from finn_gewinnt.domain.game import Game
from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.vision import scene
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
    assert not turns.exists()
    put(client, "/api/darts/0", BULL)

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


def test_correction_is_saved_with_images_without_confirm(client, session, source, turns):
    play(session, source, throw(1, "before"), throw(1, "after"))
    assert not turns.exists()

    put(client, "/api/darts/0", BULL)

    folder, meta = saved(turns)
    (dart,) = meta["darts"]
    assert not meta["verified"]
    assert (dart["recognized"]["field"], dart["confirmed"]["field"]) == ("D20", "BULL")
    for key in ("before", "after", "empty"):
        assert storage.load_images(folder, dart[key])

    client.delete("/api/darts/0?turn=1")
    assert saved(turns)[1]["darts"][0]["confirmed"] is None


def test_correction_after_undo_is_saved_with_images(client, session, source, turns):
    play(session, source, throw(1, "before"))
    start(client, "Anna", "Ben")
    play(session, source, throw(1, "after"))
    take(client)
    assert not turns.exists()
    turn = undo(client).json()["turn"]

    put(client, "/api/darts/0", BULL, turn)

    dart = saved(turns)[1]["darts"][0]
    assert dart["confirmed"]["field"] == "BULL"
    assert dart["before"] and dart["after"]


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


@pytest.fixture
def doubted(monkeypatch):
    """Die Erkennung setzt bei jedem Treffer den Prüfhinweis."""
    found = scene.recognize

    def with_hint(*args):
        result = found(*args)
        return replace(result, hit=replace(result.hit, check=True))

    monkeypatch.setattr(scene, "recognize", with_hint)


def checks(state):
    return [dart["check"] for dart in state["darts"]]


def test_hint_is_shown_until_the_dart_is_corrected(client, session, source, doubted):
    play(session, source, throw(1, "before"), throw(1, "after"))
    assert checks(enter(client, T20)) == [True, False]

    assert checks(put(client, "/api/darts/0", BULL).json()) == [False, False]


def test_hint_survives_undo_and_restart(source, turns, tmp_path, doubted):
    def restarted():
        ids = {name: name for name in calibrations()}
        session = LiveSession(source, calibrations(), turns, ids, store=GameStorage(tmp_path))
        return session, TestClient(create_live_app(session), base_url="http://localhost")

    session, client = restarted()
    start(client, "Anna", "Ben")
    play(session, source, throw(1, "before"), throw(1, "after"))
    take(client)
    assert checks(undo(client).json()) == [True]
    take(client)

    assert checks(undo(restarted()[1]).json()) == [True]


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


def undo(client):
    return client.post("/api/game/undo", json={})


def current(client):
    return client.get("/api/state").json()


def thrower(state):
    return state["game"]["thrower"]


def test_recalled_darts_can_be_changed_and_score_again(client):
    start(client, "Anna", "Ben")
    take(client, *MAXIMUM)

    state = undo(client).json()

    assert (thrower(state), rests(state), state["total"]) == ("Anna", [321, 501], 180)
    turn = state["turn"]
    put(client, "/api/darts/0", T19, turn)
    client.delete(f"/api/darts/1?turn={turn}")
    assert rests(put(client, "/api/darts", D12, turn).json()) == [360, 501]

    state = take(client)

    assert (thrower(state), rests(state), state["darts"]) == ("Ben", [360, 501], [])


def test_recalled_turn_gets_a_new_number(client):
    start(client, "Anna", "Ben")
    first = current(client)["turn"]
    second = take(client, *MAXIMUM)["turn"]

    assert undo(client).json()["turn"] not in (first, second)
    for turn in (first, second):
        assert put(client, "/api/darts", T20, turn).status_code == 409
        assert client.delete(f"/api/darts/0?turn={turn}").status_code == 409
        assert client.post("/api/confirm", json={"turn": turn}).status_code == 409


def test_undo_goes_back_to_the_start_of_the_game(client):
    start(client, "Anna", "Ben")
    for positions in ((T20,), (T19,), (D12,)):
        take(client, *positions)

    for name, total in (("Anna", 24), ("Ben", 57), ("Anna", 60)):
        state = undo(client).json()
        assert (thrower(state), state["total"]) == (name, total)

    assert rests(state) == [441, 501]
    assert not state["game"]["undoable"]
    response = undo(client)
    assert response.status_code == 422
    assert "keine Aufnahme" in response.json()["detail"]


def test_undo_is_refused_while_new_darts_would_be_lost(client):
    assert undo(client).status_code == 409
    start(client, "Anna", "Ben")
    take(client, *MAXIMUM)
    state = enter(client, T20)
    assert not state["game"]["undoable"]

    response = undo(client)

    assert response.status_code == 409
    assert "enthält Darts" in response.json()["detail"]
    assert current(client)["total"] == 60
    state = client.delete(f"/api/darts/0?turn={state['turn']}").json()
    assert state["game"]["undoable"]
    assert undo(client).status_code == 200


def test_changed_recalled_turn_is_not_dropped(client):
    start(client, "Anna", "Ben")
    take(client, T20)
    take(client, T19)
    state = undo(client).json()
    assert state["game"]["undoable"]

    state = put(client, "/api/darts/0", D12, state["turn"]).json()

    assert not state["game"]["undoable"]
    assert undo(client).status_code == 409


def test_fallen_first_dart_leaves_the_turn_to_its_player(client, session, source):
    play(session, source, throw(1, "before"))
    start(client, "Anna", "Ben")
    # Der Dart fällt heraus, die Scheibe gilt als leergezogen
    play(session, source, throw(1, "after"), throw(1, "before"))
    assert thrower(current(client)) == "Ben"

    undo(client)
    play(session, source, throw(2, "before"), throw(3, "before"))
    state = current(client)

    assert (thrower(state), len(state["darts"])) == ("Anna", 3)
    total = state["total"]
    play(session, source, throw(1, "before"))
    state = current(client)
    assert (thrower(state), rests(state)) == ("Ben", [501 - total, 501])


@pytest.mark.parametrize(
    ("last", "leg", "next_thrower"),
    [(D12, 2, "Ben"), (T20, 1, "Ben")],
    ids=["finish_bleibt", "finish_falsch"],
)
def test_finish_can_be_undone_after_the_next_leg_began(client, last, leg, next_thrower):
    start(client, "Anna", "Ben", legs=2)
    for _ in range(2):
        take(client, *MAXIMUM)
        take(client)
    state = take(client, T20, T19, D12)
    assert (state["game"]["leg"], thrower(state)) == (2, "Ben")

    state = undo(client).json()

    assert (state["game"]["leg"], thrower(state), state["game"]["finish"]) == (1, "Anna", True)
    assert state["game"]["players"][0]["legs"] == 1  # Vorschau des Finishs
    put(client, "/api/darts/2", last, state["turn"])
    state = take(client)
    assert (state["game"]["leg"], thrower(state)) == (leg, next_thrower)


def test_undo_reopens_a_finished_game(client):
    start(client, "Anna")
    take(client, *MAXIMUM)
    take(client, *MAXIMUM)
    assert take(client, T20, T19, D12)["game"]["over"]

    state = undo(client).json()

    # Die zurückgeholten Darts beenden das Spiel bis zur Korrektur weiter, als Vorschau
    assert (thrower(state), state["total"], state["game"]["finish"]) == ("Anna", 141, True)

    game = put(client, "/api/darts/2", T20, state["turn"]).json()["game"]

    assert (game["over"], game["winner"], game["bust"]) == (False, None, True)


def confirmed_turn(client, session, source):
    """Anna wirft D20, die Aufnahme ist bestätigt und gewertet."""
    play(session, source, throw(1, "before"))
    start(client, "Anna", "Ben")
    play(session, source, throw(1, "after"))
    turn = current(client)["turn"]
    assert client.post("/api/confirm", json={"turn": turn}).status_code == 200
    play(session, source, throw(1, "before"))


def test_recalled_turn_cannot_be_confirmed(client, session, source, turns):
    confirmed_turn(client, session, source)

    state = undo(client).json()

    assert (state["confirmable"], state["verified"]) == (False, True)
    response = client.post("/api/confirm", json={"turn": state["turn"]})
    assert response.status_code == 409
    assert "Zurückgeholte" in response.json()["detail"]
    assert saved(turns)[1]["verified"]


def test_changed_recalled_turn_is_no_longer_evaluated(client, session, source, turns):
    confirmed_turn(client, session, source)
    before = saved(turns)[1]
    # Unverändert weitergegeben bleibt sie geprüft
    undo(client)
    take(client)
    assert accuracy.evaluate(turns).right == 1
    state = undo(client).json()

    state = put(client, "/api/darts/0", BULL, state["turn"]).json()

    assert (state["verified"], state["confirmable"]) == (False, False)
    meta = saved(turns)[1]
    assert not meta["verified"]
    assert meta["darts"][0]["confirmed"]["field"] == "BULL"
    assert meta["darts"][0]["before"] == before["darts"][0]["before"]
    with pytest.raises(RecordingError, match="Keine geprüften"):
        accuracy.evaluate(turns)


def test_failed_revocation_of_a_recalled_turn_is_retried(
    client, session, source, turns, monkeypatch
):
    confirmed_turn(client, session, source)
    session._past.clear()  # Bilder weg, wie nach einem Neustart
    before = saved(turns)[1]
    turn = undo(client).json()["turn"]

    def fail(*args):
        raise RecordingError("Platte voll.")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "revoke_turn", fail)
        assert put(client, "/api/darts/0", BULL, turn).status_code == 500

    assert put(client, "/api/darts/0", BULL, turn).status_code == 200
    # Der alte Ordner behält seine Bilder, die Korrektur kommt in einen neuen
    old, new = (
        json.loads((folder / "meta.json").read_text(encoding="utf-8"))
        for folder in sorted(turns.iterdir(), key=lambda f: f.stat().st_mtime_ns)
    )
    assert old == before | {"verified": False}
    assert new["darts"][0]["confirmed"]["field"] == "BULL"


def test_confirmed_turn_dropped_by_a_second_undo_is_no_longer_evaluated(
    client, session, source, turns
):
    play(session, source, throw(1, "before"))
    start(client, "Anna", "Ben")
    take(client, T20)
    play(session, source, throw(1, "after"))
    client.post("/api/confirm", json={"turn": current(client)["turn"]})
    play(session, source, throw(1, "before"))
    undo(client)
    # Davor liegt der Ordner der von Hand eingegebenen Aufnahme
    path = sorted(turns.iterdir())[-1] / "meta.json"
    assert json.loads(path.read_text(encoding="utf-8"))["verified"]

    undo(client)

    assert not json.loads(path.read_text(encoding="utf-8"))["verified"]


def test_recalled_empty_turn_can_be_confirmed(client):
    start(client, "Anna", "Ben")
    take(client)
    undo(client)

    assert enter(client, T20)["confirmable"]


def test_simulation_plays_with_darts_by_hand(turns):
    session = LiveSession(None, {}, turns, {})
    session.start()
    client = TestClient(create_live_app(session), base_url="http://localhost")
    client.post("/api/game", json={"players": ["Anna", "Ben"], "legs_to_win": 1})

    client.post("/api/darts", json={"turn": 1, "position": [0, 0]})
    state = client.get("/api/state").json()

    assert (state["simulated"], state["confirmable"], state["total"]) == (True, False, 50)
    assert client.get("/api/board").json()["cameras"] == []
    assert client.post("/api/confirm", json={"turn": 1}).status_code == 409

    state = client.post("/api/next", json={}).json()

    assert (state["game"]["thrower"], state["game"]["players"][0]["rest"]) == ("Ben", 451)
    state = client.post("/api/game/undo", json={}).json()
    assert (state["game"]["thrower"], state["total"]) == ("Anna", 50)
    assert not turns.exists()
    session.stop()


def test_session_with_cameras_is_not_simulated(session):
    assert session.snapshot()["simulated"] is False


def test_simulation_corrects_and_announces_like_with_cameras(turns):
    def play(source):
        session = LiveSession(source, {}, turns, {})
        session.start_game(Game(("Anna", "Ben"), 1))
        session.add(1, BoardPoint(0, 0))
        session.add(1, None)
        session.correct(1, 0, BoardPoint(0, 102))
        session.remove(1, 1)
        session.next_turn()
        session.undo()
        state = session.snapshot()
        del state["calls_id"], state["simulated"], state["confirmable"]
        return state

    simulated = play(None)

    assert simulated["total"] == 60
    assert simulated["calls"]
    assert simulated == play(object())  # die Quelle wird ohne start() nie gelesen


def test_single_out_is_set_per_player_and_kept_for_a_rematch(client):
    body = {"players": ["Anna", "Ben"], "legs_to_win": 1, "single_out": ["Ben"]}
    game = client.post("/api/game", json=body).json()["game"]

    assert [player["double_out"] for player in game["players"]] == [True, False]


def test_single_out_needs_a_player_of_the_game(client):
    body = {"players": ["Anna"], "legs_to_win": 1, "single_out": ["Ben"]}

    assert client.post("/api/game", json=body).status_code == 422


def files(session):
    return [call["file"] for call in session.snapshot()["calls"]]


DARK = blacked(throw(1, "before"), "cam1")


def test_black_camera_is_reported_once_and_so_is_its_return(session, source, caplog):
    play(session, source, throw(1, "before"), DARK, DARK)

    state = session.snapshot()
    assert (state["black"], state["moved"]) == (["cam1"], [])
    assert files(session) == ["camera-1-black.mp3"]

    play(session, source, throw(1, "before"), throw(1, "before"))

    assert session.snapshot()["black"] == []
    assert files(session) == ["camera-1-black.mp3", "camera-1-back.mp3"]
    assert [(r.levelname, r.getMessage()) for r in caplog.records] == [
        ("WARNING", "cam1 (id-cam1) liefert nur schwarze Bilder"),
        ("WARNING", "cam1 (id-cam1) liefert wieder ein Bild"),
    ]


def test_game_start_announces_the_black_camera_again(session, source):
    play(session, source, DARK)

    session.start_game(Game(("Anna",), 1))
    play(session, source, DARK)

    assert files(session) == ["game-on.mp3", "camera-1-black.mp3"]

    play(session, source, throw(1, "before"))
    session.start_game(Game(("Anna",), 1))

    assert files(session)[-2:] == ["camera-1-back.mp3", "game-on.mp3"]


# Der Browser spielt nur, was noch in der Liste steht
def test_starting_and_ending_a_game_keep_unplayed_camera_calls(session, source):
    play(session, source, DARK, throw(1, "before"))
    session.start_game(Game(("Anna",), 1))
    expected = ["camera-1-black.mp3", "camera-1-back.mp3", "game-on.mp3"]

    assert files(session) == expected

    play(session, source, DARK)
    session.end_game()

    assert files(session) == [*expected[:2], "camera-1-black.mp3"]


def test_recalibration_does_not_announce_the_black_camera_again(session, source):
    play(session, source, DARK)

    session.recalibrate(calibrations(), {})
    play(session, source, DARK)

    assert files(session) == ["camera-1-black.mp3"]
