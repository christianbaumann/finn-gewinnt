"""Codestand der laufenden App: Version, ob installiert, und Commit."""

import logging
import os
import subprocess
from dataclasses import dataclass
from functools import cache
from importlib.metadata import version
from pathlib import Path

# Beim Start aus dem Repo der Ordner mit .git, installiert einer ohne
SOURCE_ROOT = Path(__file__).resolve().parents[2]
GIT_TIMEOUT_S = 5

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class AppInfo:
    version: str
    installed: bool
    commit: str | None  # nur beim Start aus dem Repo


def _commit() -> str | None:
    # Ohne .git fände Git sonst ein fremdes Repo weiter oben
    if not (SOURCE_ROOT / ".git").exists():
        return None
    try:
        return subprocess.run(
            ["git", "-C", str(SOURCE_ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=GIT_TIMEOUT_S,
            # Nur Windows kennt das Flag, ohne es blitzt ein Konsolenfenster auf
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        log.warning("Commit unbekannt: %s", error)
        return None


@cache
def app_info() -> AppInfo:
    """Je Programmlauf einmal ermittelt."""
    installed = bool(os.environ.get("FINN_GEWINNT_INSTALLED"))
    commit = None if installed else _commit()
    return AppInfo(version("finn-gewinnt"), installed, commit)
