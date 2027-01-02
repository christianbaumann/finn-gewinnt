from browser import add_players, open_setup, serve, sync_api, throw_by_hand

from finn_gewinnt.domain.board import BOARD_RADIUS, SECTOR_DEGREES, SECTORS, polar
from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession

DOUBLE, SINGLE = 165, 135


def test_two_players_play_with_correction_undo_and_result(page, tmp_path):
    store = GameStorage(tmp_path)
    session = LiveSession(None, {}, tmp_path / "turns", {}, store=store)
    with serve(create_live_app(session)) as server_url:
        expect = sync_api.expect
        page.goto(server_url)
        open_setup(page, "around_the_clock")
        add_players(page, "Anna", "Ben")
        expect(page.locator("#atc-random")).to_be_hidden()
        page.select_option("#atc-order", "random")
        expect(page.locator("#atc-random")).to_be_visible()
        page.select_option("#atc-order", "down")
        page.select_option("#atc-field", "triple")
        expect(page.locator("#atc-bull")).to_be_disabled()
        page.select_option("#atc-field", "double")
        page.uncheck("#atc-bull")
        page.click("#start")

        players = page.locator("#players li")
        expect(players).to_have_count(2)
        expect(players.locator(".rest")).to_have_text(["D20", "D20"])
        expect(players.first.locator(".next")).to_have_text("danach D19 D18 D17")

        # Das Single zählt nicht, die Korrektur aufs Double schon
        throw_by_hand(session, (20, SINGLE))
        expect(players.first).to_contain_text("Treffer 0/1")
        page.locator("#darts tr").first.click()
        page.locator("#board").click(position=point(page, 20, DOUBLE))
        expect(players.first.locator(".rest")).to_have_text("D19")
        page.click("#next")
        expect(players.nth(1)).to_have_class("thrower")
        expect(players.first).to_contain_text("Treffer 1/3")

        page.get_by_role("button", name="Rückgängig").click()
        expect(players.first).to_have_class("thrower")
        expect(page.locator("#darts tr").first).to_contain_text("D20")
        page.click("#next")
        expect(players.nth(1)).to_have_class("thrower")

        session.next_turn()  # Ben wirft 0
        for number in range(19, 1, -3):
            throw_by_hand(session, *((n, DOUBLE) for n in range(number, number - 3, -1)))
            session.next_turn()
            session.next_turn()
        throw_by_hand(session, (1, DOUBLE))
        expect(page.locator("#message")).to_have_text("Anna gewinnt")
        session.next_turn()

        expect(page.locator("#result")).to_be_visible()
        rows = page.locator("#statistics tbody tr")
        expect(rows.nth(0).locator("td")).to_contain_text(["1", "Anna"])
        expect(page.locator("#target-rates tbody tr")).to_have_count(20)
        expect(page.locator("#target-rates tbody tr").first.locator("td").first).to_have_text("D20")

        page.click("#rematch")
        expect(page.locator("#result")).to_be_hidden()
        expect(players.locator(".rest")).to_have_text(["D20", "D20"])


def test_tie_is_decided_by_choice_and_undone(page, tmp_path):
    store = GameStorage(tmp_path)
    session = LiveSession(None, {}, tmp_path / "turns", {}, store=store)
    with serve(create_live_app(session)) as server_url:
        expect = sync_api.expect
        page.goto(server_url)
        open_setup(page, "around_the_clock")
        add_players(page, "Anna", "Ben")
        page.select_option("#atc-mode", "one_dart")
        page.select_option("#atc-order", "down")
        page.uncheck("#atc-bull")
        page.click("#start")
        expect(page.locator("#players li")).to_have_count(2)
        expect(page.locator("#tiebreak")).to_be_hidden()

        for _ in range(14):
            session.next_turn()
        expect(page.locator("#message")).to_have_text("Stechen: Wer hat gewonnen?")
        expect(page.locator("#tiebreak button")).to_have_text(["Anna", "Ben"])

        page.locator("#tiebreak").get_by_role("button", name="Ben").click()
        expect(page.locator("#message")).to_have_text("Ben gewinnt")
        expect(page.locator("#tiebreak")).to_be_hidden()
        expect(page.locator("#statistics tbody tr").first).to_contain_text("Ben")

        page.click("#undo")
        expect(page.locator("#tiebreak button")).to_have_count(2)
        expect(page.locator("#result")).to_be_hidden()


def point(page, number, radius):
    """Stelle der Scheibe in mm als Position innerhalb von `#board`."""
    size = page.locator("#board").bounding_box()
    spot = polar(radius, SECTORS.index(number) * SECTOR_DEGREES)
    # Die Scheibe sitzt mittig, auch wenn das Element höher als breit ist
    scale = min(size["width"], size["height"]) / (2 * BOARD_RADIUS)
    return {
        "x": size["width"] / 2 + spot.x * scale,
        "y": size["height"] / 2 - spot.y * scale,
    }
