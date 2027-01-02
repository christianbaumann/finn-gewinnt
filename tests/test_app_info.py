"""Version, Installationsart und Commit, je Programmlauf einmal ermittelt."""

import subprocess
from importlib.metadata import version
from pathlib import Path

import pytest

from finn_gewinnt import app_info

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.delenv("FINN_GEWINNT_INSTALLED", raising=False)
    app_info.app_info.cache_clear()
    yield
    app_info.app_info.cache_clear()


def head() -> str:
    command = ["git", "-C", str(ROOT), "rev-parse", "HEAD"]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()


def test_started_from_the_repository_names_version_and_commit():
    assert app_info.app_info() == app_info.AppInfo(version("finn-gewinnt"), False, head())


def test_installed_app_has_no_commit(monkeypatch):
    monkeypatch.setenv("FINN_GEWINNT_INSTALLED", "1")

    info = app_info.app_info()

    assert (info.installed, info.commit) == (True, None)


def test_outside_a_repository_git_is_not_asked(tmp_path, monkeypatch, caplog):
    def run(*args, **kwargs):
        raise AssertionError("git gefragt")

    monkeypatch.setattr(app_info, "SOURCE_ROOT", tmp_path)
    monkeypatch.setattr(subprocess, "run", run)

    assert app_info.app_info().commit is None
    assert not caplog.records


@pytest.mark.parametrize(
    "error",
    [
        FileNotFoundError("git"),
        subprocess.CalledProcessError(128, "git", stderr="kaputt"),
        subprocess.TimeoutExpired("git", 1),
    ],
)
def test_failing_git_is_logged_and_leaves_no_commit(error, monkeypatch, caplog):
    def run(*args, **kwargs):
        raise error

    monkeypatch.setattr(subprocess, "run", run)

    assert app_info.app_info().commit is None
    assert "Commit unbekannt" in caplog.text


def test_git_opens_no_console_window(monkeypatch):
    flags = []

    def run(command, **kwargs):
        flags.append(kwargs["creationflags"])
        return subprocess.CompletedProcess(command, 0, "abc\n")

    monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", 0x08000000, raising=False)
    monkeypatch.setattr(subprocess, "run", run)

    assert app_info.app_info().commit == "abc"
    assert flags == [0x08000000]


def test_determined_once_per_run(monkeypatch):
    first = app_info.app_info()
    monkeypatch.setenv("FINN_GEWINNT_INSTALLED", "1")

    assert app_info.app_info() is first
