"""Bedienung der Kalibrierseite im echten Browser mit gespeicherten Bildern."""

import contextlib
import io
import re
import shutil
import socket
import threading
import time
import wave
from contextlib import contextmanager
from dataclasses import replace

import cv2
import numpy as np
import pytest
import uvicorn
from conftest import FIXTURE
from sequence import Clock, blacked, calibrations, throw

from finn_gewinnt import cli, storage
from finn_gewinnt.cameras import live
from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, BoardPoint, polar
from finn_gewinnt.domain.game import Game
from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.vision import scene
from finn_gewinnt.vision.calibration import click_points
from finn_gewinnt.web import server, version_app
from finn_gewinnt.web.app import create_app
from finn_gewinnt.web.cameras import ReplayCatalog
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.server import choose_cameras, create_session_app
from finn_gewinnt.web.session import LiveSession

sync_api = pytest.importorskip("playwright.sync_api")
TIMEOUT_MS = 60_000
sync_api.expect.set_options(timeout=TIMEOUT_MS)  # sonst 5 s, zu wenig für langsame Rechner


@contextmanager
def serve(app):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(target=server.run, args=([sock],), daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.01)
    try:
        yield f"http://127.0.0.1:{sock.getsockname()[1]}"
    finally:
        server.should_exit = True
        thread.join()


class Player:
    """Kameras, die eine leere Scheibe und dann den ersten Dart zeigen."""

    def __init__(self):
        clock = Clock()
        self.queue = [*clock.frames(throw(1, "before")), *clock.frames(throw(1, "after"))]

    def read(self):
        time.sleep(0.01)
        # Das letzte Bild bleibt stehen
        return self.queue.pop(0) if len(self.queue) > 1 else self.queue[0]


@pytest.fixture
def url(tmp_path):
    with serve(create_app(ReplayCatalog(FIXTURE), tmp_path)) as server_url:
        yield server_url


@pytest.fixture
def page():
    with sync_api.sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except sync_api.Error:
            pytest.skip("Chromium fehlt: uv run playwright install chromium")
        page = browser.new_page(viewport={"width": 1400, "height": 1100})
        page.set_default_timeout(TIMEOUT_MS)
        yield page
        browser.close()


def click_image(page, point):
    page.locator("#view").scroll_into_view_if_needed()
    box = page.locator("#view").bounding_box()
    x, y = point
    page.mouse.click(box["x"] + x * box["width"] / 1280, box["y"] + y * box["height"] / 720)


def test_calibrate_all_cameras_and_save(url, page, truth, tmp_path):
    expect = sync_api.expect
    message = page.locator("#message")
    page.goto(url)
    expect(page.locator("#slots img")).to_have_count(3)
    expect(page.locator("#embedded")).to_be_hidden()
    page.click("#capture")

    page.wait_for_selector("#calibration:not([hidden])")
    for point in reversed(truth["cam1"]["clicks"]):
        click_image(page, point)
    expect(message).to_contain_text("gegen den Uhrzeigersinn")

    for name in ("cam1", "cam2", "cam3"):
        expect(page.locator("#save")).to_be_disabled()
        page.click(f"[data-camera={name}]")
        for point in truth[name]["clicks"]:
            click_image(page, point)
        expect(page.locator(f"[data-camera={name}]")).to_contain_text("✓")
    click_image(page, truth["cam3"]["crossings"][0]["pixel"])
    expect(message).to_contain_text(re.compile(r": \d+ Punkte"))
    page.click("#save")

    expect(message).to_contain_text("Gespeichert")
    assert (tmp_path / "meta.json").exists()


def test_live_page_shows_darts_and_lost_connection(page, tmp_path):
    ids = {name: name for name in calibrations()}
    session = LiveSession(Player(), calibrations(), tmp_path / "turns", ids)
    with serve(create_live_app(session)) as server_url:
        session.start()
        page.goto(server_url)
        expect = sync_api.expect

        expect(page.locator("#darts tr").first).to_contain_text("D20")
        expect(page.locator("#total")).to_have_text("Summe: 40")
        expect(page.locator("#board .marker")).to_have_count(1)
        expect(page.locator("#cameras img")).to_have_count(3)

        # Treffer anklicken, dann ins Bull
        page.locator("#darts tr").first.click()
        page.locator("#board").click()
        expect(page.locator("#darts tr").first).to_contain_text("korrigiert")
        expect(page.locator("#total")).to_have_text("Summe: 50")

        # Auch der Punkt auf der Scheibe wählt den Treffer und hebt die Wahl wieder auf
        for count in (1, 0):
            page.locator("#board .marker").click()
            expect(page.locator("#darts tr.selected")).to_have_count(count)
        expect(page.locator("#hint")).to_contain_text("Punkt auf der Scheibe")

        # Nur erfasste Darts haben einen Mülleimer
        buttons = page.locator("#darts button")
        expect(buttons).to_have_count(1)
        for count in (2, 3):
            page.click("#bounce")
            expect(buttons).to_have_count(count)
            settled(page)
        # Der zweite Klick eines Doppelklicks träfe den nachgerückten Dart
        second = page.get_by_role("button", name="Treffer #2 löschen")
        second.dispatch_event("click", {"detail": 2})
        second.dblclick()
        expect(buttons).to_have_count(2)
        expect(page.locator("#darts tr").nth(1)).to_contain_text("von Hand")
        expect(page.locator("#darts tr.selected")).to_have_count(0)
        settled(page)
        second.click()
        expect(buttons).to_have_count(1)
        expect(page.locator("#darts tr").first).to_contain_text("korrigiert")

        settled(page)
        page.click("#confirm")
        expect(page.locator("#confirm")).to_have_text("Gespeichert")
        assert len(list((tmp_path / "turns").iterdir())) == 1

        settled(page)
        page.click("#next")
        expect(page.locator("#turn")).to_have_text("Aufnahme 2")
        expect(page.locator("#board .marker")).to_have_count(0)
        session.stop()

    expect(page.locator("#connection")).to_contain_text("Keine Verbindung")


def test_dart_to_check_is_marked_until_corrected(page, tmp_path, monkeypatch):
    found = scene.recognize

    def with_hint(*args):
        result = found(*args)
        return replace(result, hit=replace(result.hit, check=True))

    monkeypatch.setattr(scene, "recognize", with_hint)
    ids = {name: name for name in calibrations()}
    session = LiveSession(Player(), calibrations(), tmp_path / "turns", ids)
    with serve(create_live_app(session)) as server_url:
        session.start()
        page.goto(server_url)
        expect = sync_api.expect
        first = page.locator("#darts tr").first
        expect(first).to_contain_text("bitte prüfen")

        # Ein von Hand ergänzter Dart hat keinen Hinweis
        page.click("#bounce")
        expect(page.locator("#darts tr").nth(1)).to_contain_text("von Hand")
        expect(page.locator("#darts .check")).to_have_count(1)

        settled(page)
        first.click()
        page.locator("#board").click()
        expect(first).to_contain_text("korrigiert")
        expect(page.locator("#darts .check")).to_have_count(0)
        session.stop()


class Board:
    """Kameras, deren Bild der Test während des Laufs wechselt."""

    def __init__(self, images):
        self.images, self.clock = images, Clock()

    def read(self):
        time.sleep(0.01)
        return next(self.clock.frames(self.images))


def test_two_players_start_a_game_and_throw(page, tmp_path):
    board = Board(throw(1, "before"))
    ids = {name: name for name in calibrations()}
    store = GameStorage(tmp_path)
    session = LiveSession(board, calibrations(), tmp_path / "turns", ids, store=store)
    with serve(create_live_app(session)) as server_url:
        session.start()
        expect = sync_api.expect
        page.goto(server_url)
        # Ohne Zusatz wie ", Bewegung": erst dann ist die leere Scheibe als Vergleichsbild erfasst
        expect(page.locator("#status")).to_have_text("0/3 Darts")
        expect(page.locator("#scoreboard")).to_be_hidden()

        page.get_by_text("501 spielen").click()
        for count, name in enumerate(("Ben", "Caro", "Anna"), start=1):
            page.fill("#name", name)
            page.press("#name", "Enter")
            expect(page.locator("#names li")).to_have_count(count)
        page.fill("#name", "Anna")
        page.press("#name", "Enter")
        expect(page.locator("#setup-notice")).to_contain_text("nur einmal")
        expect(page.locator("#names li")).to_have_count(3)

        page.get_by_role("button", name="Caro abwählen").click()
        page.get_by_role("button", name="Anna nach oben").click()
        expect(page.locator("#names li span")).to_have_text(["Anna", "Ben"])
        page.click("#start")

        players = page.locator("#players li")
        expect(players).to_have_count(2)
        expect(page.locator("#setup")).to_be_hidden()
        expect(players.first).to_have_class("thrower")
        expect(players.first.locator(".rest")).to_have_text("501")
        expect(page.locator("#legs")).to_have_text("Leg 1, Gewinn-Legs 1")
        expect(page.locator("#lead")).to_have_text("Rückstand/Vorsprung: 0")

        board.images = throw(1, "after")
        expect(players.first.locator(".rest")).to_have_text("461")
        expect(players.first).to_have_class("thrower")

        board.images = throw(1, "before")
        expect(players.nth(1)).to_have_class("thrower")
        expect(players.first.locator(".rest")).to_have_text("461")
        expect(players.first).to_contain_text("zuletzt 40")
        expect(players.first).to_contain_text("Ø 40,0")
        expect(page.locator("#lead")).to_have_text("Rückstand/Vorsprung: -40")

        # Der zweite Klick eines Doppelklicks darf den Nächsten nicht mit 0 werten
        page.click("#next")
        expect(players.first).to_have_class("thrower")
        page.locator("#next").dispatch_event("click", {"detail": 2})
        page.wait_for_timeout(500)
        expect(players.first).to_have_class("thrower")
        expect(players.first).to_contain_text("zuletzt 40")

        # Zurück zur ersten Aufnahme, ein Doppelklick geht nur eine zurück
        undo = page.get_by_role("button", name="Rückgängig")
        undo.click()
        expect(players.nth(1)).to_have_class("thrower")
        undo.dispatch_event("click", {"detail": 2})
        page.wait_for_timeout(500)
        expect(players.nth(1)).to_have_class("thrower")
        undo.click()
        expect(page.locator("#darts tr").first).to_contain_text("D20")
        expect(players.first.locator(".rest")).to_have_text("461")
        expect(page.locator("#confirm")).to_be_disabled()
        expect(undo).to_be_disabled()

        # Treffer ins Bull korrigieren, dann ist das Zurückholen gesperrt
        page.locator("#darts tr").first.click()
        page.locator("#board").click()
        expect(players.first.locator(".rest")).to_have_text("451")
        expect(undo).to_be_disabled()
        page.click("#next")
        expect(players.nth(1)).to_have_class("thrower")
        expect(players.first).to_contain_text("zuletzt 50")
        expect(undo).to_be_enabled()

        page.click("#end")
        expect(page.locator("#scoreboard")).to_be_hidden()
        expect(page.locator("#setup")).to_be_visible()
        session.stop()


def throw_by_hand(session, *fields):
    """Eine Aufnahme ohne Kameras, noch nicht gewertet. Felder als (Zahl, Radius)."""
    turn = session.snapshot()["turn"]
    for number, radius in fields:
        session.add(turn, polar(radius, SECTORS.index(number) * SECTOR_DEGREES))


def test_result_after_the_last_finish_offers_rematch_and_new_game(page, tmp_path):
    ids = {name: name for name in calibrations()}
    store = GameStorage(tmp_path)
    board = Board(throw(1, "before"))
    session = LiveSession(board, calibrations(), tmp_path / "turns", ids, store=store)
    t20, t19, d12 = (20, 102), (19, 102), (12, 165)

    # Der Zweite gewinnt, damit sich Startreihenfolge und Rangliste unterscheiden
    def play_to_the_finish():
        for _ in range(2):
            session.next_turn()  # Anna wirft 0
            throw_by_hand(session, t20, t20, t20)  # Ben
            session.next_turn()
        session.next_turn()
        throw_by_hand(session, t20, t19, d12)

    fetched = serve_calls(page)
    with serve(create_live_app(session)) as server_url:
        session.start()
        expect = sync_api.expect
        page.goto(server_url)
        # Vor dem ersten Stand gestartet gälte "Game On" als alte Ansage
        sync_api.expect(page.locator("#status")).to_contain_text("Darts")
        page.get_by_text("501 spielen").click()
        for name in ("Anna", "Ben"):
            page.fill("#name", name)
            page.press("#name", "Enter")
        # Erst mit beiden Namen in der Aufstellung starten, sie kommen vom Server
        expect(page.locator("#names li")).to_have_count(2)
        page.click("#start")
        players = page.locator("#players li")
        expect(players).to_have_count(2)

        play_to_the_finish()
        # Bis zum Ziehen ist das Finish nur eine Vorschau
        expect(page.locator("#message")).to_have_text("Ben gewinnt")
        expect(page.locator("#result")).to_be_hidden()

        session.next_turn()
        expect(page.locator("#result")).to_be_visible()
        rows = page.locator("#statistics tbody tr")
        expect(rows.nth(0).locator("td")).to_have_text(
            ["1", "Ben", "167,0", "167,0", "180", "0", "1", "2", "141", "100 %"]
        )
        expect(rows.nth(1).locator("td")).to_have_text(
            ["2", "Anna", "0,0", "0,0", "0", "0", "0", "0", "-", "-"]
        )

        # Auch nach dem Spielende lässt sich die letzte Aufnahme zurückholen
        page.get_by_role("button", name="Rückgängig").click()
        expect(page.locator("#result")).to_be_hidden()
        session.next_turn()
        expect(page.locator("#result")).to_be_visible()

        assert fetched.count("game-on") == 1
        page.click("#rematch")
        expect(page.locator("#result")).to_be_hidden()
        expect(page.locator("#players .rest")).to_have_text(["501", "501"])
        expect(page.locator("#players .name")).to_have_text(["Anna", "Ben"])
        rematch = store.load_running_game()[1]
        assert (rematch.players, rematch.turns) == (("Anna", "Ben"), ())
        for _ in range(200):
            if fetched.count("game-on") == 2:
                break
            page.wait_for_timeout(100)
        assert fetched.count("game-on") == 2

        play_to_the_finish()
        session.next_turn()
        page.click("#new")
        expect(page.locator("#result")).to_be_hidden()
        expect(page.locator("#scoreboard")).to_be_hidden()
        expect(page.locator("#name")).to_be_visible()
        expect(page.locator("#names li span")).to_have_text(["Anna", "Ben"])

        # Allein gibt es keine Rangliste und damit keinen Platz
        page.get_by_role("button", name="Ben abwählen").click()
        page.click("#start")
        expect(players).to_have_count(1)
        for _ in range(2):
            throw_by_hand(session, t20, t20, t20)
            session.next_turn()
        throw_by_hand(session, t20, t19, d12)
        session.next_turn()
        expect(page.locator("#statistics th:visible").first).to_have_text("Spieler")
        expect(page.locator("#statistics tbody td").first).to_have_text("Anna")
        session.stop()


def test_saved_players_are_offered_as_text(page, tmp_path):
    name = "Jörg <img src=x> & A/B?#"
    store = GameStorage(tmp_path)
    store.add_player(name)
    ids = {n: n for n in calibrations()}
    board = Board(throw(1, "before"))
    session = LiveSession(board, calibrations(), tmp_path / "turns", ids, store=store)
    with serve(create_live_app(session)) as server_url:
        session.start()
        expect = sync_api.expect
        page.goto(server_url)
        page.get_by_text("501 spielen").click()
        expect(page.locator("#saved li span")).to_have_text([name])
        expect(page.locator("#names li")).to_have_count(0)

        choose = page.get_by_role("button", name=f"{name} auswählen")
        choose.click()
        expect(page.locator("#names li span")).to_have_text([name])
        expect(choose).to_be_disabled()
        page.click("#start")
        expect(page.locator("#players .name")).to_have_text([name])
        expect(page.locator("#players img, #saved img")).to_have_count(0)
        expect(page.locator("#storage-error")).to_be_hidden()

        page.click("#end")
        page.get_by_role("button", name=f"{name} entfernen").click()
        expect(page.locator("#saved li")).to_have_count(0)
        expect(page.locator("#names li")).to_have_count(0)
        assert store.players() == []

        # Ein Schreibfehler wird gemeldet, das Spiel läuft trotzdem
        (tmp_path / "players.json").unlink()
        (tmp_path / "players.json").mkdir()
        shutil.rmtree(tmp_path / "games")
        (tmp_path / "games").write_text("im Weg", encoding="utf-8")
        page.fill("#name", "Anna")
        page.press("#name", "Enter")
        expect(page.locator("#setup-notice")).to_contain_text("players.json")
        expect(page.locator("#names li span")).to_have_text(["Anna"])
        page.click("#start")
        expect(page.locator("#players .name")).to_have_text(["Anna"])
        expect(page.locator("#storage-error")).to_contain_text("games")
        session.stop()


@pytest.mark.parametrize("installed", [True, False])
def test_newer_release_is_linked_only_in_the_installed_app(page, tmp_path, monkeypatch, installed):
    monkeypatch.setattr(version_app, "version", lambda name: "0.9.0")
    monkeypatch.setattr(version_app, "latest_release", lambda: "0.10.0")
    if installed:
        monkeypatch.setenv("FINN_GEWINNT_INSTALLED", "1")
    else:
        monkeypatch.delenv("FINN_GEWINNT_INSTALLED", raising=False)
    session = LiveSession(None, {}, tmp_path / "turns", {})
    with serve(create_live_app(session)) as server_url:
        expect = sync_api.expect
        with page.expect_response("**/api/version"):
            page.goto(server_url)

        footer = page.locator("#version")
        if installed:
            expect(footer).to_contain_text("Version 0.9.0")
            link = footer.get_by_role("link", name="Neue Version 0.10.0")
            expect(link).to_have_attribute("href", re.compile("/releases/tag/v0.10.0$"))
        else:
            expect(footer).to_be_hidden()


def tone(seconds=0.05):
    """Kurze stille Tondatei, der Browser erkennt das Format am Inhalt."""
    content = io.BytesIO()
    with wave.open(content, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(8000)
        file.writeframes(bytes(2 * round(8000 * seconds)))
    return content.getvalue()


def serve_calls(page, missing=(), long=()):
    """Stellt erzeugte Tondateien bereit und sammelt die abgerufenen Namen."""
    fetched = []

    def answer(route):
        folder, name = route.request.url.rsplit("/", 2)[1:]
        prefix = "" if folder == "ansagen" else f"{folder}/"
        fetched.append(prefix + name.removesuffix(".mp3"))
        if fetched[-1] in missing:
            route.fulfill(status=404)
        else:
            seconds = 60 if fetched[-1] in long else 0.05
            route.fulfill(body=tone(seconds), content_type="audio/wav")

    page.route("**/ansagen/*", answer)
    page.route("**/ansagen-echt/*", answer)
    return fetched


def enter_turn(session, *positions):
    for position in positions:
        session.add(session.snapshot()["turn"], BoardPoint(*position))
    session.next_turn()


def wait_for(page, fetched, names):
    for _ in range(200):
        if len(fetched) >= len(names):
            break
        page.wait_for_timeout(100)
    assert fetched == names


T20, S20 = (0, 102), (0, 135)


def test_calls_play_one_after_another_and_not_again_after_reload(page, tmp_path):
    ids = {name: name for name in calibrations()}
    store = GameStorage(tmp_path)  # ohne ihn gibt es keine Spielerrouten
    session = LiveSession(Board(throw(1, "before")), calibrations(), tmp_path, ids, store=store)
    fetched = serve_calls(page, missing=("game-on",))
    with serve(create_live_app(session)) as server_url:
        session.start()
        page.goto(server_url)
        # Vor dem ersten Stand gestartet gälte "Game On" als alte Ansage
        sync_api.expect(page.locator("#status")).to_contain_text("Darts")
        page.get_by_text("501 spielen").click()
        page.fill("#name", "Anna")
        page.press("#name", "Enter")
        sync_api.expect(page.locator("#names li")).to_have_count(1)
        page.click("#start")
        wait_for(page, fetched, ["game-on"])

        enter_turn(session, T20, T20, T20)
        enter_turn(session, T20, T20, T20)
        expected = ["game-on", "180", "180", "du-brauchst", "141"]
        wait_for(page, fetched, expected)

        page.reload()
        sync_api.expect(page.locator("#players li")).to_have_count(1)
        page.wait_for_timeout(500)
        assert fetched == expected

        enter_turn(session, S20)
        wait_for(page, fetched, [*expected, "du-brauchst", "121"])
        sync_api.expect(page.locator("#sound")).to_be_hidden()
        session.stop()


# Wie ein Browser, der Ton erst nach einem Klick erlaubt
BLOCK_SOUND = """
window.played = [];
window.addEventListener("click", () => (window.clicked = true), true);
HTMLMediaElement.prototype.play = function () {
  if (!window.clicked) return Promise.reject(new DOMException("", "NotAllowedError"));
  window.played.push(this.src.split("/").pop());
  setTimeout(() => this.onended?.());
  return Promise.resolve();
};
"""


def test_blocked_sound_shows_a_button(page, tmp_path):
    ids = {name: name for name in calibrations()}
    session = LiveSession(Board(throw(1, "before")), calibrations(), tmp_path, ids)
    session.start_game(Game(("Anna",), 1))
    page.add_init_script(BLOCK_SOUND)
    with serve(create_live_app(session)) as server_url:
        session.start()
        expect = sync_api.expect
        page.goto(server_url)
        expect(page.locator("#players li")).to_have_count(1)
        expect(page.locator("#sound")).to_be_hidden()

        for position in (T20, T20, T20):
            session.add(session.snapshot()["turn"], BoardPoint(*position))
        expect(page.locator("#sound")).to_contain_text("sperrt den Ton")

        page.get_by_role("button", name="Ton einschalten").click()
        expect(page.locator("#sound")).to_be_hidden()
        page.wait_for_function("window.played.includes('180.mp3')")

        # Läuft der Ton nach einem anderen Klick wieder, verschwindet der Hinweis
        page.evaluate("document.getElementById('sound').hidden = false")
        page.click("#next")
        expect(page.locator("#turn")).to_have_text("Aufnahme 2")
        for position in (T20, T20, T20):
            session.add(session.snapshot()["turn"], BoardPoint(*position))
        expect(page.locator("#sound")).to_be_hidden()
        session.stop()


def test_only_a_new_server_starts_the_numbers_again(page, tmp_path):
    ids = {name: name for name in calibrations()}
    session = LiveSession(Board(throw(1, "before")), calibrations(), tmp_path, ids)
    fetched = serve_calls(page)
    state = {}

    def announce(server, *numbers):
        calls = [{"number": n, "file": f"{n}.mp3", "delay_ms": 0} for n in numbers]
        state.update(calls_id=server, calls=calls, calls_last=max(numbers))
        for _ in range(2):  # mindestens eine Antwort mit diesem Stand ist verarbeitet
            with page.expect_response("**/api/state"):
                pass

    page.route("**/api/state", lambda route: route.fulfill(json={**session.snapshot(), **state}))
    with serve(create_live_app(session)) as server_url:
        state.update(calls_id="a", calls=[], calls_last=3)
        page.goto(server_url)
        announce("a", 1, 2, 3)
        announce("a", 1, 2, 3, 4)
        announce("a", 1, 2)  # überholte Antwort
        announce("a", 1, 2, 3, 4)
        wait_for(page, fetched, ["4"])

        announce("b", 1)
        wait_for(page, fetched, ["4", "1"])


def test_ended_game_drops_the_pending_rest(page, tmp_path):
    ids = {name: name for name in calibrations()}
    session = LiveSession(Board(throw(1, "before")), calibrations(), tmp_path, ids)
    fetched = serve_calls(page)
    session.start_game(Game(("Anna",), 1))
    with serve(create_live_app(session)) as server_url:
        page.goto(server_url)
        sync_api.expect(page.locator("#players li")).to_have_count(1)
        enter_turn(session, T20, T20, T20)
        enter_turn(session, T20, T20, T20)
        wait_for(page, fetched, ["180", "180"])

        page.click("#end")
        page.wait_for_timeout(3000)

        assert fetched == ["180", "180"]


def test_paused_sound_does_not_stop_the_following(page, tmp_path):
    ids = {name: name for name in calibrations()}
    session = LiveSession(Board(throw(1, "before")), calibrations(), tmp_path, ids)
    fetched = serve_calls(page, long=("game-on",))
    with serve(create_live_app(session)) as server_url:
        page.goto(server_url)
        sync_api.expect(page.locator("#status")).to_contain_text("Darts")
        session.start_game(Game(("Anna",), 1))
        page.wait_for_function("!player.paused && player.currentTime > 0")

        page.evaluate("player.pause()")
        enter_turn(session, T20, T20, T20)

        wait_for(page, fetched, ["game-on", "180"])


# Zufall festgelegt: nacheinander erster, letzter, erster Clip
FIXED_RANDOM = """
const values = [0, 0.99, 0];
Math.random = () => values.shift() ?? 0;
"""


def test_recorded_180_plays_a_random_clip_and_is_remembered(page, tmp_path):
    ids = {name: name for name in calibrations()}
    session = LiveSession(Board(throw(1, "before")), calibrations(), tmp_path, ids)
    fetched = serve_calls(page)
    page.add_init_script(FIXED_RANDOM)
    session.start_game(Game(("Anna", "Ben"), 1))
    with serve(create_live_app(session)) as server_url:
        expect = sync_api.expect
        page.goto(server_url)
        expect(page.locator("#players li")).to_have_count(2)
        expect(page.locator("#voice")).to_have_value("ai")
        enter_turn(session, T20, T20, T20)
        expected = ["180"]
        wait_for(page, fetched, expected)

        page.select_option("#voice", "recording")
        for _ in range(3):
            enter_turn(session, T20, T20, T20)
        expected += [f"ansagen-echt/180-{n}" for n in (2, 3, 2)]
        expected += ["du-brauchst", "141"]
        wait_for(page, fetched, expected)

        page.reload()
        expect(page.locator("#players li")).to_have_count(2)
        expect(page.locator("#voice")).to_have_value("recording")
        session.start_game(Game(("Anna",), 1))
        expected += ["game-on"]
        wait_for(page, fetched, expected)
        enter_turn(session, T20, T20, T20)
        expected += ["ansagen-echt/180-2"]
        wait_for(page, fetched, expected)

        page.select_option("#voice", "ai")
        enter_turn(session, T20, T20, T20)
        expected += ["180", "du-brauchst", "141"]
        wait_for(page, fetched, expected)


@pytest.mark.parametrize(("random", "clip"), [(0, "180-2.mp3"), (0.99, "180-3.mp3")])
def test_recorded_180_plays_the_shipped_clip(page, tmp_path, random, clip):
    """Ohne nachgestellte Route: der Browser spielt die Datei aus dem Repo."""
    ids = {name: name for name in calibrations()}
    session = LiveSession(Board(throw(1, "before")), calibrations(), tmp_path, ids)
    page.add_init_script(f"Math.random = () => {random};")
    session.start_game(Game(("Anna",), 1))
    with serve(create_live_app(session)) as server_url:
        page.goto(server_url)
        sync_api.expect(page.locator("#players li")).to_have_count(1)
        page.select_option("#voice", "recording")
        enter_turn(session, T20, T20, T20)

        page.wait_for_function(
            "path => player.src.endsWith(path) && player.currentTime > 0",
            arg=f"ansagen-echt/{clip}",
        )


def test_moved_camera_warning_leads_to_recalibration(page, tmp_path):
    images = throw(1, "before")
    references = dict(images)
    shift = np.float32([[1, 0, 10], [0, 1, 0]])
    references["cam2"] = cv2.warpAffine(images["cam2"], shift, (1280, 720))
    ids = {name: name for name in images}
    data = tmp_path / "calibration"
    storage.save_calibration(data, references, ids, calibrations())

    class Still:
        def read(self):
            time.sleep(0.01)
            self.clock = getattr(self, "clock", Clock())
            return next(self.clock.frames(images))

    session = LiveSession(Still(), calibrations(), tmp_path / "turns", ids, references)
    with serve(create_session_app(session, data)) as server_url:
        session.start()
        expect = sync_api.expect
        page.goto(server_url)
        expect(page.locator("#moved")).to_contain_text("cam2 ist verrutscht")

        page.get_by_role("link", name="cam2 neu kalibrieren").click()
        expect(page.locator("h1")).to_have_text("Neukalibrierung cam2")
        expect(page.locator("#slots img")).to_have_count(1)
        expect(page.locator("#help")).not_to_contain_text("cam3")
        page.click("#capture")
        page.wait_for_selector("#calibration:not([hidden])")
        for point in click_points(calibrations()["cam2"]):
            click_image(page, point)
        page.click("#save")

        expect(page.locator("#status")).to_contain_text("0/3 Darts")
        expect(page.locator("#moved")).to_be_empty()
        session.stop()


def test_black_camera_warning_disappears_with_the_picture(page, tmp_path):
    images = throw(1, "before")
    board = Board(images)
    ids = {name: name for name in images}
    session = LiveSession(board, calibrations(), tmp_path / "turns", ids, dict(images))
    fetched = serve_calls(page)
    with serve(create_live_app(session)) as server_url:
        session.start()
        expect = sync_api.expect
        page.goto(server_url)
        # Erst nach dem ersten Stand, sonst gälte der Ausfall als alte Ansage
        expect(page.locator("#turn")).to_have_text("Aufnahme 1")
        board.images = blacked(images, "cam1")
        warning = page.locator("#black")
        expect(warning).to_have_text(
            "cam1 liefert nur schwarze Bilder und zählt nicht. "
            "USB-Kabel neu stecken oder neu starten."
        )
        expect(warning.get_by_role("link")).to_have_count(0)
        expect(page.locator("#moved")).to_be_empty()

        board.images = images
        expect(warning).to_be_empty()
        expect(page.locator("#moved")).to_be_empty()
        wait_for(page, fetched, ["camera-1-black", "camera-1-back"])
        session.stop()


def test_recalibrating_all_cameras_from_a_running_game(page, tmp_path):
    images = throw(1, "before")
    ids = {name: name for name in images}
    data = tmp_path / "calibration"
    storage.save_calibration(data, images, ids, calibrations())
    session = LiveSession(Board(images), calibrations(), tmp_path / "turns", ids, images)
    session.start_game(Game(("Anna", "Ben"), 1))
    enter_turn(session, T20)
    with serve(create_session_app(session, data)) as server_url:
        session.start()
        expect = sync_api.expect
        page.goto(server_url)
        rest = page.locator("#players .rest")
        expect(rest).to_have_text(["441", "501"])
        expect(page.locator("#status")).to_have_text("0/3 Darts")
        menu = page.locator("#recalibrate summary")
        everything = page.get_by_role("link", name="alle", exact=True)
        links = page.locator("#recalibrate a")
        expect(links).to_have_text(["cam1", "cam2", "cam3", "alle"])

        menu.click()
        page.get_by_role("link", name="cam2", exact=True).click()
        expect(page.locator("h1")).to_have_text("Neukalibrierung cam2")
        expect(page.locator("#slots img")).to_have_count(1)
        page.get_by_role("link", name="Zurück").click()
        expect(rest).to_have_text(["441", "501"])

        menu.click()
        everything.click()
        expect(page.locator("#embedded")).to_contain_text("Darts ziehen")
        page.get_by_role("link", name="Zurück").click()
        expect(rest).to_have_text(["441", "501"])

        menu.click()
        everything.click()
        expect(page.locator("#slots img")).to_have_count(3)
        page.click("#capture")
        page.wait_for_selector("#calibration:not([hidden])")
        for name in ("cam1", "cam2", "cam3"):
            page.click(f"[data-camera={name}]")
            for point in click_points(calibrations()[name]):
                click_image(page, point)
            expect(page.locator(f"[data-camera={name}]")).to_contain_text("✓")
        page.click("#save")

        expect(rest).to_have_text(["441", "501"])
        expect(page.locator("#players li").nth(1)).to_have_class("thrower")
        session.stop()


def test_choosing_cameras_by_hand_ends_the_selection_server(page):
    images = throw(1, "before")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    chosen = []
    thread = threading.Thread(
        target=lambda: chosen.append(choose_cameras(port, images, images)), daemon=True
    )
    thread.start()
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        with contextlib.suppress(sync_api.Error):
            page.goto(url)
            break
        time.sleep(0.1)

    selects = page.locator("select")
    selects.nth(0).select_option("cam2")
    selects.nth(1).select_option("cam1")
    page.click("#assign")
    thread.join(10)

    assert chosen == [{"cam1": "cam2", "cam2": "cam1", "cam3": "cam3"}]


def settled(page):
    """Solange `live.js` auf eine Antwort wartet, verfällt der nächste Klick."""
    page.wait_for_function("!busy")


def click_board(page, number, radius, turned=0):
    """Klick auf die Stelle der Scheibe in mm, wartet auf den gezählten Dart."""
    point = polar(radius, SECTORS.index(number) * SECTOR_DEGREES + turned)
    settled(page)
    page.locator("#board").scroll_into_view_if_needed()
    darts = page.locator("#board .marker")
    count = darts.count()
    at = page.locator("#board").evaluate(
        "(svg, [x, y]) => { const p = new DOMPoint(x, y).matrixTransform(svg.getScreenCTM());"
        " return [p.x, p.y]; }",
        [point.x, -point.y],
    )
    page.mouse.click(*at)
    sync_api.expect(darts).to_have_count(count + 1)
    settled(page)  # auch vor "Nächste Aufnahme"


def test_simulation_plays_a_leg_by_clicking_the_board(page, tmp_path):
    session = LiveSession(None, {}, tmp_path / "turns", {}, store=GameStorage(tmp_path))
    t20, t19, d12 = (20, 102), (19, 102), (12, 165)
    with serve(create_live_app(session)) as server_url:
        session.start()
        expect = sync_api.expect
        page.goto(server_url)
        expect(page.locator("#simulation")).to_be_visible()
        for hidden in ("#status", "#confirm", "#recalibrate"):
            expect(page.locator(hidden)).to_be_hidden()
        expect(page.locator("#cameras img")).to_have_count(0)

        page.get_by_text("501 spielen").click()
        page.fill("#name", "Anna")
        page.press("#name", "Enter")
        expect(page.locator("#names li")).to_have_count(1)
        # Das scrollt die Seite, die Scheibe ist danach ganz zu sehen
        page.click("#start")
        rest = page.locator("#players .rest")
        expect(rest).to_have_text("501")

        for remaining in ("321", "141"):
            # Nebeneinander von rechts nach links: das Label steht rechts über dem Treffer,
            # ein Klick darauf würde ihn nur wählen
            for turned in (7, 0, -7):
                click_board(page, *t20, turned)
            page.click("#next")
            expect(page.locator("#darts tr").first).not_to_contain_text("T20")
            expect(rest).to_have_text(remaining)

        for field in (t20, t19, d12):
            click_board(page, *field)
        page.click("#next")
        expect(page.locator("#result")).to_be_visible()
        session.stop()


def test_start_calibrates_and_then_shows_the_game_page(page, images, truth, tmp_path, monkeypatch):
    """`start` ohne Kalibrierung: nach "Speichern" folgt unter derselben Adresse die Spielseite."""

    class Cameras:
        def __init__(self, indices):
            self.board = Board({f"cam{n}": images[f"cam{i + 1}"] for n, i in enumerate(indices, 1)})

        def read(self):
            return self.board.read()

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

    found = [live.CameraInfo(n, "Kamera", f"replay-cam{n + 1}", True) for n in range(3)]
    monkeypatch.setattr(live, "list_cameras", lambda: found)
    monkeypatch.setattr(live, "LiveCameras", Cameras)
    monkeypatch.setattr(server, "LiveCatalog", lambda: ReplayCatalog(FIXTURE))
    monkeypatch.setattr(cli, "DATA_DIR", tmp_path)
    servers = []
    original = server._server

    def remember(app, port):
        servers.append(original(app, port))
        return servers[-1]

    monkeypatch.setattr(server, "_server", remember)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    data = tmp_path / "calibration"
    args = ["start", "--port", str(port), "--data", str(data), "--turns", str(tmp_path / "turns")]
    thread = threading.Thread(target=cli.main, args=(args,), daemon=True)
    thread.start()
    try:
        while not (servers and servers[0].started):
            assert thread.is_alive()
            time.sleep(0.01)
        expect = sync_api.expect
        page.goto(f"http://127.0.0.1:{port}")
        expect(page.locator("#slots img")).to_have_count(3)
        page.click("#capture")
        page.wait_for_selector("#calibration:not([hidden])")
        for name in ("cam1", "cam2", "cam3"):
            page.click(f"[data-camera={name}]")
            for point in truth[name]["clicks"]:
                click_image(page, point)
            expect(page.locator(f"[data-camera={name}]")).to_contain_text("✓")
        page.click("#save")

        expect(page.locator("#status")).to_have_text("0/3 Darts")
        expect(page.locator("#board")).to_be_visible()
    finally:
        for running in servers:
            running.should_exit = True
        thread.join(TIMEOUT_MS / 1000)
    assert not thread.is_alive()


def test_switches_between_no_cameras_simulation_and_calibration(
    page, images, tmp_path, monkeypatch
):
    """`start` ohne Kameras: die Schalter führen unter derselben Adresse durch die Modi."""
    plugged, once = [], []  # `once`: Antworten, die nur für eine Suche gelten

    class Cameras:
        def __init__(self, indices):
            self.board = Board({f"cam{n}": images[f"cam{n}"] for n in (1, 2, 3)})

        def read(self):
            return self.board.read()

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

    monkeypatch.setattr(live, "list_cameras", lambda: once.pop() if once else list(plugged))
    monkeypatch.setattr(live, "LiveCameras", Cameras)
    monkeypatch.setattr(server, "LiveCatalog", lambda: ReplayCatalog(FIXTURE))
    monkeypatch.setattr(cli, "DATA_DIR", tmp_path)
    servers = []
    original = server._server

    def remember(app, port):
        servers.append(original(app, port))
        return servers[-1]

    monkeypatch.setattr(server, "_server", remember)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    args = ["start", "--port", str(port), "--data", str(tmp_path / "calibration")]
    thread = threading.Thread(target=cli.main, args=(args,), daemon=True)
    thread.start()
    try:
        while not (servers and servers[0].started):
            assert thread.is_alive()
            time.sleep(0.01)
        expect = sync_api.expect
        page.goto(f"http://127.0.0.1:{port}")
        notice = page.locator("#switch-notice")
        expect(notice).to_contain_text("0 USB-Kameras")
        page.get_by_role("button", name="Erneut suchen").click()
        expect(page.get_by_role("button", name="Erneut suchen")).to_be_enabled()

        # Die Suche gelingt, danach fehlen die Kameras wieder: derselbe Modus, neuer Server
        once.append([live.CameraInfo(n, "Kamera", f"replay-cam{n + 1}", True) for n in range(3)])
        page.evaluate("window.stale = true")
        page.get_by_role("button", name="Erneut suchen").click()
        page.wait_for_function("!window.stale")
        expect(notice).to_contain_text("0 USB-Kameras")

        page.get_by_role("button", name="Simulation starten").click()
        expect(page.locator("#simulation")).to_be_visible()

        plugged.extend(live.CameraInfo(n, "Kamera", f"replay-cam{n + 1}", True) for n in range(3))
        page.get_by_role("button", name="Kamerabetrieb").click()
        expect(page.locator("#slots img")).to_have_count(3)

        page.get_by_role("button", name="Simulation").click()
        expect(page.locator("#simulation")).to_be_visible()
        expect(page.get_by_role("button", name="Kamerabetrieb")).to_be_visible()
    finally:
        for running in servers:
            running.should_exit = True
        thread.join(60)


def test_double_out_is_chosen_per_player(page, tmp_path):
    session = LiveSession(None, {}, tmp_path / "turns", {}, store=GameStorage(tmp_path))
    with serve(create_live_app(session)) as server_url:
        session.start()
        expect = sync_api.expect
        page.goto(server_url)
        page.get_by_text("501 spielen").click()
        for name in ("Anna", "Ben"):
            page.fill("#name", name)
            page.press("#name", "Enter")
        rules = page.locator("#names li input")
        expect(rules).to_have_count(2)
        rules.nth(1).uncheck()
        # Umsortieren baut die Liste neu auf, die Wahl bleibt beim Namen
        page.get_by_role("button", name="Ben nach oben").click()
        expect(rules.nth(0)).not_to_be_checked()
        expect(rules.nth(1)).to_be_checked()
        # Entfernt und neu angelegt gilt wieder die Vorgabe
        page.get_by_role("button", name="Ben entfernen").click()
        expect(rules).to_have_count(1)
        page.fill("#name", "Ben")
        page.press("#name", "Enter")
        expect(rules.nth(1)).to_be_checked()
        rules.nth(1).uncheck()
        page.get_by_role("button", name="Ben nach oben").click()
        page.click("#start")
        cards = page.locator("#players li")
        expect(cards.nth(0)).to_contain_text("Single Out")
        expect(cards.nth(1)).to_contain_text("Double Out")
        session.stop()
