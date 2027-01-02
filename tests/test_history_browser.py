"""Verlauf je Spieler im echten Browser: Werte, Liste und Löschen."""

from browser import serve, sync_api

from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, polar
from finn_gewinnt.domain.turn import Confidence, Dart
from finn_gewinnt.domain.x01 import X01
from finn_gewinnt.game_storage import GameStorage, Status
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession


def dart(number, radius):
    point = polar(radius, SECTORS.index(number) * SECTOR_DEGREES)
    return Dart(point, 3, Confidence.SURE)


T20, T19, D12 = dart(20, 102), dart(19, 102), dart(12, 165)


def test_history_is_shown_and_a_game_deleted_after_asking(page, tmp_path):
    store = GameStorage(tmp_path)
    turns = ((T20,) * 3, (Dart(),), (T20,) * 3, (Dart(),), (T20, T19, D12))
    game = X01(("Anna", "Ben"), 1, turns=turns)
    for number in ("20260101-120000-000000", "20260102-120000-000000"):
        store.save_game(number, game, Status.FINISHED)
    session = LiveSession(None, {}, tmp_path / "turns", {}, store=store)
    expect = sync_api.expect
    values = page.locator("#history .values td")
    games = page.locator("#history .games tbody tr")

    with serve(create_live_app(session)) as url:
        page.goto(url)
        page.click("#history summary")
        expect(page.locator("#history h3")).to_have_text("501")
        expect(values).to_have_text(["2", "2", "100 %", "167,0", "141", "100 %"])
        expect(games).to_have_count(2)
        expect(games.first).to_contain_text("02.01.2026")

        page.select_option("#history-player", "Ben")
        expect(values).to_have_text(["2", "0", "0 %", "0,0", "-", "-"])

        # Abgelehnte Rückfrage löscht nichts
        page.once("dialog", lambda dialog: dialog.dismiss())
        games.first.get_by_role("button").click()
        expect(games).to_have_count(2)

        page.once("dialog", lambda dialog: dialog.accept())
        games.first.get_by_role("button").click()
        expect(games).to_have_count(1)
        expect(values.first).to_have_text("1")
        expect(page.locator("#history-player")).to_have_value("Ben")

    assert [played.id for played in store.finished_games()] == ["20260101-120000-000000"]
