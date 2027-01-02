"""Cricket zu zweit in der Simulation."""

from browser import (
    add_players,
    click_board,
    open_setup,
    serve,
    serve_calls,
    settled,
    sync_api,
    throw_by_hand,
)

from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession

TRIPLE = 102


def throw(session, *numbers):
    throw_by_hand(session, *((number, TRIPLE) for number in numbers))


def test_two_players_correct_undo_and_see_the_result(page, tmp_path):
    session = LiveSession(None, {}, tmp_path / "turns", {}, store=GameStorage(tmp_path))
    serve_calls(page)
    expect = sync_api.expect
    with serve(create_live_app(session)) as url:
        page.goto(url)
        open_setup(page, "cricket")
        add_players(page, "Anna", "Ben")
        page.select_option("#cricket-scoring", "no_score")
        page.click("#start")
        rows = page.locator("#cricket tbody tr")
        twenty, points = rows.nth(0).locator("td"), rows.nth(7).locator("td")
        expect(page.locator("#cricket caption")).to_have_text("Cricket, No Score")

        # Korrektur: der Treffer in der 20 zählt nach dem Verschieben ins Bull
        click_board(page, 20, TRIPLE)
        expect(twenty.nth(0)).to_have_text("(X)")
        page.locator("#darts tr").first.click()
        page.locator("#board").click()
        expect(twenty.nth(0)).to_have_text("")
        expect(rows.nth(6).locator("td").nth(0)).to_have_text("X")  # Bull
        settled(page)

        page.click("#next")
        expect(page.locator("#cricket thead td.thrower")).to_have_text("Ben")
        settled(page)
        page.click("#undo")
        expect(page.locator("#cricket thead td.thrower")).to_have_text("Anna")
        expect(rows.nth(6).locator("td").nth(0)).to_have_text("X")  # Korrektur kommt mit zurück

        session.next_turn()
        for numbers in ((), (20, 19, 18), (), (17, 16, 15), ()):
            throw(session, *numbers)
            session.next_turn()
        # Anna fehlt nur noch das halbe Bull. Erst klicken, wenn die Seite die Aufnahme kennt
        turn = session.snapshot()["turn"]
        expect(page.locator("#turn")).to_have_text(f"Aufnahme {turn}")
        settled(page)
        page.locator("#board").click()

        expect(page.locator("#message")).to_have_text("Anna gewinnt")
        expect(points.nth(0)).to_have_text("0")
        expect(page.locator("#result")).to_be_hidden()
        settled(page)
        page.click("#next")
        expect(page.locator("#result")).to_be_visible()
        expect(page.locator("#statistics tbody tr").first.locator("td").nth(1)).to_have_text("Anna")

        page.click("#rematch")
        expect(page.locator("#result")).to_be_hidden()
        expect(twenty.nth(0)).to_have_text("")
