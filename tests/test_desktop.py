import json
import os
import socket
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from finn_gewinnt import cli, desktop
from finn_gewinnt.cameras.source import CameraError


class ModeHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"mode": "live", "switches": []}).encode())

    def log_message(self, *args):
        pass


@contextmanager
def app_on(port):
    server = ThreadingHTTPServer(("127.0.0.1", port), ModeHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@pytest.fixture
def home(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("FINN_GEWINNT_INSTALLED", "")
    return tmp_path / "finn-gewinnt"


@pytest.fixture
def opened(monkeypatch):
    urls = []
    monkeypatch.setattr(desktop.webbrowser, "open", urls.append)
    return urls


@pytest.fixture
def prompts(monkeypatch):
    asked = []
    monkeypatch.setattr("builtins.input", asked.append)
    return asked


def log_text(home, name="finn-gewinnt.log"):
    return (home / "log" / name).read_text(encoding="utf-8")


def test_starts_in_data_folder_of_user(monkeypatch, home, port, opened, prompts):
    calls = []

    def run(argv):
        calls.append((argv, Path.cwd(), os.environ["FINN_GEWINNT_INSTALLED"]))
        return 0

    monkeypatch.setattr(cli, "main", run)

    assert desktop.main(["--simulate", "--port", str(port)]) == 0
    assert calls == [(["start", "--simulate", "--port", str(port)], home.resolve(), "1")]
    assert not prompts


def test_second_start_only_opens_browser(monkeypatch, home, port, opened, prompts):
    monkeypatch.setattr(cli, "main", lambda argv: pytest.fail("zweiter Server"))

    with app_on(port):
        assert desktop.main(["--port", str(port)]) == 0

    assert opened == [f"http://127.0.0.1:{port}"]
    assert not prompts
    assert not (home / "log").exists()


def test_occupied_port_gives_message(home, port, opened, prompts, capsys):
    with socket.socket() as other:
        other.bind(("127.0.0.1", port))
        other.listen()
        assert desktop.main(["--port", str(port)]) == 1

    assert f"Fehler: Port {port} ist belegt" in capsys.readouterr().err
    assert len(prompts) == 1
    assert not opened


def test_opens_browser_once_server_answers(monkeypatch, home, port, prompts):
    opened = []
    seen = threading.Event()

    def open_browser(url):
        opened.append(url)
        seen.set()

    def run(argv):
        with app_on(port):
            assert seen.wait(10)
        return 0

    monkeypatch.setattr(desktop.webbrowser, "open", open_browser)
    monkeypatch.setattr(cli, "main", run)

    assert desktop.main(["--port", str(port)]) == 0
    assert opened == [f"http://127.0.0.1:{port}"]


def test_camera_error_is_logged_and_waits(monkeypatch, home, port, opened, prompts, capsys):
    def fail(args):
        raise CameraError("Kamera weg.")

    monkeypatch.setattr(cli, "_start", fail)

    assert desktop.main(["--port", str(port)]) == 1
    assert capsys.readouterr().err == "Fehler: Kamera weg.\n"
    assert "Fehler: Kamera weg." in log_text(home)
    assert len(prompts) == 1


def test_unexpected_error_keeps_traceback_in_log(monkeypatch, home, port, opened, prompts, capsys):
    def fail(argv):
        raise ZeroDivisionError("kaputt")

    monkeypatch.setattr(cli, "main", fail)

    assert desktop.main(["--port", str(port)]) == 1
    output = capsys.readouterr()
    assert "Unerwarteter Fehler" in output.err
    assert "Traceback" not in output.out + output.err
    assert "Traceback" in log_text(home) and "kaputt" in log_text(home)
    assert len(prompts) == 1


def test_server_that_cannot_start_waits(monkeypatch, home, port, opened, prompts, capsys):
    def fail(argv):
        raise SystemExit(1)

    monkeypatch.setattr(cli, "main", fail)

    assert desktop.main(["--port", str(port)]) == 1
    assert "Fehler:" in capsys.readouterr().err
    assert len(prompts) == 1


@pytest.mark.parametrize("error", [EOFError, RuntimeError, KeyboardInterrupt])
def test_waiting_without_input_does_not_crash(monkeypatch, home, port, opened, error):
    def no_input(prompt):
        raise error

    monkeypatch.setattr("builtins.input", no_input)
    monkeypatch.setattr(cli, "main", lambda argv: 1)

    assert desktop.main(["--port", str(port)]) == 1


def test_keeps_log_of_previous_start(monkeypatch, home, port, opened, prompts):
    for text in ("erster Start äöü", "zweiter Start"):
        monkeypatch.setattr(cli, "main", lambda argv, text=text: print(text) or 0)
        desktop.main(["--port", str(port)])

    assert log_text(home) == "zweiter Start\n"
    assert log_text(home, "finn-gewinnt.previous.log") == "erster Start äöü\n"
