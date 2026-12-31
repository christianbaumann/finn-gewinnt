"""Einstieg der installierten App: `start` mit Daten beim Nutzer, Browser und Log."""

import json
import os
import socket
import sys
import threading
import traceback
import urllib.request
import webbrowser
from collections.abc import Iterator
from contextlib import contextmanager, redirect_stderr, redirect_stdout, suppress
from http.client import HTTPException
from pathlib import Path

APP_DIR = "finn-gewinnt"
# Relativ zum Datenordner, in den `main` wechselt
LOG_FILE = Path("log", "finn-gewinnt.log")
PREVIOUS_LOG_FILE = Path("log", "finn-gewinnt.previous.log")
ANSWER_TIMEOUT_S = 2.0
CONNECT_TIMEOUT_S = 1.0
POLL_S = 0.2
INTERRUPTED = 130


class _Tee:
    """Schreibt in die Konsole und ins Log."""

    def __init__(self, console, log):
        self._streams = (console, log)

    def write(self, text: str) -> int:
        for stream in self._streams:
            stream.write(text)
        return len(text)

    def flush(self) -> None:
        for stream in self._streams:
            stream.flush()

    def isatty(self) -> bool:
        # uvicorn fragt danach, ohne Terminal keine Farbcodes im Log
        return False


@contextmanager
def _logging() -> Iterator[None]:
    LOG_FILE.parent.mkdir(exist_ok=True)
    # Hält ein anderer Start das Log offen, hängt dieser an
    with suppress(OSError):
        LOG_FILE.replace(PREVIOUS_LOG_FILE)
    with (
        LOG_FILE.open("a", encoding="utf-8", buffering=1) as log,
        redirect_stdout(_Tee(sys.stdout, log)),
        redirect_stderr(_Tee(sys.stderr, log)),
    ):
        yield


def _answers(url: str) -> bool:
    """Läuft unter der Adresse schon die App?"""
    # Ohne Proxy: ein Systemproxy darf die lokale Anfrage nicht abfangen
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"{url}/api/mode", timeout=ANSWER_TIMEOUT_S) as response:
            return "mode" in json.load(response)
    except (OSError, HTTPException, ValueError, TypeError):
        return False


def _occupied(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=CONNECT_TIMEOUT_S):
            return True
    except OSError:
        return False


def _open_when_ready(url: str, stopped: threading.Event) -> None:
    while not stopped.wait(POLL_S):
        if _answers(url):
            webbrowser.open(url)
            return


def _run(argv: list[str]) -> int:
    folder = Path(os.environ["LOCALAPPDATA"]) / APP_DIR
    folder.mkdir(parents=True, exist_ok=True)
    os.chdir(folder)
    os.environ["FINN_GEWINNT_INSTALLED"] = "1"
    # Erst hier, damit auch ein Fehler beim Laden der Bibliotheken gemeldet wird
    from finn_gewinnt import cli
    from finn_gewinnt.web.server import HOST

    port = cli.build_parser().parse_args(argv).port
    url = f"http://{HOST}:{port}"
    if _answers(url):
        webbrowser.open(url)
        return 0
    if _occupied(HOST, port):
        print(f"Fehler: Port {port} ist belegt, ein anderes Programm nutzt ihn.", file=sys.stderr)
        return 1
    with _logging():
        stopped = threading.Event()
        threading.Thread(target=_open_when_ready, args=(url, stopped), daemon=True).start()
        try:
            return cli.main(argv)
        finally:
            stopped.set()


def _report_unexpected() -> None:
    """Kurze Meldung in die Konsole, der Traceback nur ins Log."""
    with suppress(OSError):
        LOG_FILE.parent.mkdir(exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
    print(f"Fehler: Unerwarteter Fehler. Details in {LOG_FILE.resolve()}", file=sys.stderr)


def _wait_for_enter() -> None:
    """Hält das Konsolenfenster offen, damit die Meldung lesbar bleibt."""
    # Ohne Eingabekanal wirft input() EOFError, OSError oder RuntimeError
    with suppress(EOFError, OSError, RuntimeError, KeyboardInterrupt):
        input("Enter schließt das Fenster.")


def main(argv: list[str] | None = None) -> int:
    try:
        code = _run(["start", *(sys.argv[1:] if argv is None else argv)])
    except KeyboardInterrupt:
        code = INTERRUPTED
    except SystemExit as error:
        # argparse oder uvicorn, wenn der Server nicht starten kann
        code = error.code or 0
        if code:
            print("Fehler: Start fehlgeschlagen, siehe Meldung oben.", file=sys.stderr)
    except Exception:
        _report_unexpected()
        code = 1
    if code not in (0, INTERRUPTED):
        _wait_for_enter()
    return code


if __name__ == "__main__":
    sys.exit(main())
