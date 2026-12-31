"""Hinweis auf eine neue Version, ohne Anfragen an GitHub."""

import io
import json
import urllib.request
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError

import pytest
from fastapi.testclient import TestClient

from finn_gewinnt.web import version_app
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession

NOTHING = {"version": None, "update": None}


class GitHub:
    """Ersatz für `urlopen`: liefert `answer` als JSON oder wirft es."""

    def __init__(self):
        self.answer = {"tag_name": "v0.9.0"}
        self.requests = []

    def __call__(self, url, timeout=None):
        self.requests.append((url, timeout))
        if isinstance(self.answer, Exception):
            raise self.answer
        body = self.answer if isinstance(self.answer, bytes) else json.dumps(self.answer).encode()
        return io.BytesIO(body)


@pytest.fixture(autouse=True)
def github(monkeypatch):
    fake = GitHub()
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    monkeypatch.setattr(version_app, "version", lambda name: "0.9.0")
    monkeypatch.delenv("FINN_GEWINNT_INSTALLED", raising=False)
    version_app.latest_release.cache_clear()
    return fake


@pytest.fixture
def installed(monkeypatch):
    monkeypatch.setenv("FINN_GEWINNT_INSTALLED", "1")


def ask(tmp_path):
    app = create_live_app(LiveSession(None, {}, tmp_path, {}))
    response = TestClient(app, base_url="http://localhost").get("/api/version")
    assert response.status_code == 200
    return response.json()


def test_without_installation_nothing_is_asked(github, tmp_path):
    assert ask(tmp_path) == NOTHING
    assert github.requests == []


@pytest.mark.parametrize("tag", ["v0.10.0", "v1.0.0"])
def test_newer_release_is_linked(github, installed, tmp_path, tag):
    github.answer = {"tag_name": tag}

    assert ask(tmp_path) == {
        "version": "0.9.0",
        "update": {
            "version": tag[1:],
            "url": f"https://github.com/christianbaumann/finn-gewinnt/releases/tag/{tag}",
        },
    }


@pytest.mark.parametrize("tag", ["v0.9.0", "v0.8.5"])
def test_same_or_older_release_shows_only_the_version(github, installed, tmp_path, tag):
    github.answer = {"tag_name": tag}

    assert ask(tmp_path) == {"version": "0.9.0", "update": None}


@pytest.mark.parametrize(
    "answer",
    [
        URLError("kein Netz"),
        TimeoutError("zu langsam"),
        HTTPError("url", 404, "Not Found", None, None),
        IncompleteRead(b""),
        b"<html>",
        [],
        {},
        {"tag_name": None},
        {"tag_name": "nightly"},
    ],
)
def test_failed_request_gives_no_hint_but_a_log_entry(github, installed, tmp_path, caplog, answer):
    github.answer = answer

    assert ask(tmp_path) == {"version": "0.9.0", "update": None}
    assert "Keine Auskunft über neue Versionen" in caplog.text


def test_github_is_asked_once_per_run_with_timeout(github, installed, tmp_path):
    ask(tmp_path)
    ask(tmp_path)

    assert github.requests == [(version_app.LATEST_RELEASE, version_app.TIMEOUT_S)]
