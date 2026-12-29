"""Bedienung der Kalibrierseite im echten Browser mit gespeicherten Bildern."""

import re
import socket
import threading
import time

import pytest
import uvicorn
from conftest import FIXTURE

from finn_gewinnt.web.app import create_app
from finn_gewinnt.web.cameras import ReplayCatalog

sync_api = pytest.importorskip("playwright.sync_api")
TIMEOUT_MS = 60_000


@pytest.fixture
def url(tmp_path):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    app = create_app(ReplayCatalog(FIXTURE), tmp_path)
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(target=server.run, args=([sock],), daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.01)
    yield f"http://127.0.0.1:{sock.getsockname()[1]}"
    server.should_exit = True
    thread.join()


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
