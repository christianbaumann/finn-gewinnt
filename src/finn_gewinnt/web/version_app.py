"""Version der installierten App und Hinweis auf ein neueres Release."""

import json
import logging
import os
import re
import threading
import urllib.request
from functools import cache
from http.client import HTTPException
from importlib.metadata import version

from fastapi import FastAPI

REPOSITORY = "christianbaumann/finn-gewinnt"
LATEST_RELEASE = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
TIMEOUT_S = 5
TAG = re.compile(r"v(\d+\.\d+\.\d+)")

log = logging.getLogger(__name__)
_lock = threading.Lock()  # zwei Seiten zugleich sollen nur einmal fragen


def _numbers(release: str) -> tuple[int, ...]:
    return tuple(int(part) for part in release.split("."))


@cache
def latest_release() -> str | None:
    """Version des neuesten Releases, je Programmlauf einmal erfragt."""
    try:
        with urllib.request.urlopen(LATEST_RELEASE, timeout=TIMEOUT_S) as response:
            tag = json.load(response)["tag_name"]
        found = TAG.fullmatch(tag)
        if not found:
            raise ValueError(f"unerwarteter Tag {tag!r}")
    except (OSError, HTTPException, ValueError, KeyError, TypeError) as error:
        log.warning("Keine Auskunft über neue Versionen: %s", error)
        return None
    return found[1]


def _status() -> dict:
    # Nur die installierte App fragt bei GitHub, aus dem Repo gestartet nicht
    if not os.environ.get("FINN_GEWINNT_INSTALLED"):
        return {"version": None, "update": None}
    installed = version("finn-gewinnt")
    with _lock:
        latest = latest_release()
    update = None
    if latest and _numbers(latest) > _numbers(installed):
        url = f"https://github.com/{REPOSITORY}/releases/tag/v{latest}"
        update = {"version": latest, "url": url}
    return {"version": installed, "update": update}


def add_version_route(app: FastAPI) -> None:
    """Vor dem Einhängen statischer Dateien unter / aufrufen."""

    @app.get("/api/version")
    def current() -> dict:
        return _status()
