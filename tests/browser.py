"""Gemeinsame Helfer der Browsertests, die Fixture `page` steht in conftest.py."""

import io
import socket
import threading
import time
import wave
from contextlib import contextmanager

import pytest
import uvicorn
from sequence import Clock

from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, BoardPoint, polar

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


@contextmanager
def open_page():
    with sync_api.sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except sync_api.Error:
            pytest.skip("Chromium fehlt: uv run playwright install chromium")
        page = browser.new_page(viewport={"width": 1400, "height": 1100})
        page.set_default_timeout(TIMEOUT_MS)
        yield page
        browser.close()


class Board:
    """Kameras, deren Bild der Test während des Laufs wechselt."""

    def __init__(self, images):
        self.images, self.clock = images, Clock()

    def read(self):
        time.sleep(0.01)
        return next(self.clock.frames(self.images))


def open_setup(page, game_type="x01"):
    """Klappt den Spielstart auf und wählt die Spielart."""
    page.click("#setup summary")
    page.select_option("#game-type", game_type)


def add_players(page, *names):
    for name in names:
        page.fill("#name", name)
        page.press("#name", "Enter")
    # Erst mit allen Namen in der Aufstellung weiter, sie kommen vom Server
    sync_api.expect(page.locator("#names li")).to_have_count(len(names))


def throw_by_hand(session, *fields):
    """Eine Aufnahme ohne Kameras, noch nicht gewertet. Felder als (Zahl, Radius)."""
    turn = session.snapshot()["turn"]
    for number, radius in fields:
        session.add(turn, polar(radius, SECTORS.index(number) * SECTOR_DEGREES))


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
