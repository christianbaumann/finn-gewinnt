"""Spike: Lässt sich eine abgezogene Kamera im laufenden Prozess neu öffnen?

Aufruf im Projektordner, `finn-gewinnt` vorher beenden:

    uv sync
    uv run python tools/reconnect_spike.py

Ablauf, sobald die Sekundenzeilen laufen (zwischen den Schritten je 30 s warten):

1. Eine Kamera abziehen.
2. Am selben Anschluss wieder anstecken.
3. Dieselbe oder eine andere Kamera abziehen und an einem anderen Anschluss anstecken.
4. Mit Strg+C beenden.

Nicht ins Konsolenfenster klicken, unter Windows hält eine Markierung das Programm an.

Zurückmelden: den Ordner des Laufs in data/reconnect-spike/ (Pfad steht am Anfang und Ende),
welche Schritte wann passiert sind, ob das Programm hing oder abstürzte, und ob die
Bilder `neu-*.png` im selben Ordner die jeweils abgezogene Kamera zeigen.
"""

import faulthandler
import platform
import sys
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

import cv2

from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.source import CameraError
from finn_gewinnt.image_file import write_image

LOST_NO_FRAME_S = live.READ_TIMEOUT_S
LOST_BLACK_S = 5.0
RETRY_OPEN_S = 5.0
LIST_INTERVAL_S = 1.0
SLOW_CALL_S = 0.5

folder = Path("data/reconnect-spike") / datetime.now().strftime("%Y%m%d-%H%M%S")
log_lock = threading.Lock()


def log(text: str) -> None:
    line = f"{datetime.now().strftime('%H:%M:%S.%f')[:-3]} {text}"
    with log_lock:
        print(line, flush=True)
        with (folder / "log.txt").open("a", encoding="utf-8") as file:
            file.write(line + "\n")


class LoggedCapture:
    """Protokolliert Dauer und Ergebnis von read() und release() eines VideoCapture."""

    def __init__(self, label: str, index: int, capture: cv2.VideoCapture):
        self.label = label
        self.index = index
        self.released = False
        self.capture = capture
        self.reading_since: float | None = None
        self.releasing_since: float | None = None
        self.failed = 0
        self.slowest = 0.0
        self.was_ok = True

    def isOpened(self) -> bool:
        return self.capture.isOpened()

    def read(self):
        start = self.reading_since = time.monotonic()
        try:
            ok, image = self.capture.read()
        except cv2.error as error:
            log(f"{self.label}: read() wirft nach {time.monotonic() - start:.3f} s: {error}")
            raise
        finally:
            self.reading_since = None
        duration = time.monotonic() - start
        self.slowest = max(self.slowest, duration)
        self.failed += not ok
        if ok != self.was_ok or duration > SLOW_CALL_S:
            log(f"{self.label}: read() liefert ok={ok} nach {duration:.3f} s")
        self.was_ok = ok
        return ok, image

    def release(self) -> None:
        log(f"{self.label}: release() beginnt")
        self.releasing_since = time.monotonic()
        self.capture.release()
        log(f"{self.label}: release() fertig nach {time.monotonic() - self.releasing_since:.3f} s")
        self.releasing_since = None
        self.released = True


class Slot:
    """Eine der 3 Kameras mit ihrem aktuellen Lese-Thread."""

    def __init__(self, name: str, info: live.CameraInfo, reader: live._Reader):
        self.name = name
        self.info = info
        self.reader = reader
        self.lost = False
        self.counted = 0
        self.seen_at = time.monotonic()
        self.bright_at = time.monotonic()
        self.tried_at = 0.0
        self.blocked = ""
        # check() und die Übernahme einer neu geöffneten Kamera laufen in zwei Threads
        self.lock = threading.Lock()

    def check(self) -> str:
        with self.lock:
            return self._check()

    def _check(self) -> str:
        """Zeile für die Sekundenausgabe, merkt dabei den Ausfall."""
        now = time.monotonic()
        reader, capture = self.reader, self.reader.capture
        frame, count = reader.latest, reader.count
        frames, self.counted = count - self.counted, count
        # Ohne neues Bild sagt das letzte nichts über die Helligkeit
        brightest = int(frame.image.max()) if frames else None
        if frames:
            self.seen_at = now
        if brightest:
            self.bright_at = now
        state = f"{self.name}={frames} (max={'-' if brightest is None else brightest}"
        if capture.failed:
            state += f", Fehler={capture.failed}"
        state += f", read max={capture.slowest:.2f} s"
        capture.failed, capture.slowest = 0, 0.0
        for call, since in (("read", capture.reading_since), ("release", capture.releasing_since)):
            if since is not None and now - since > SLOW_CALL_S:
                state += f", {call}() hängt seit {now - since:.1f} s"
        if not self.lost:
            reason = None
            if now - self.seen_at > LOST_NO_FRAME_S:
                reason = f"{LOST_NO_FRAME_S:.0f} s ohne Bild"
            elif now - self.bright_at > LOST_BLACK_S:
                reason = f"{LOST_BLACK_S:.0f} s nur schwarz"
            if reason:
                log(f"{self.name} ausgefallen: {reason}")
                # Der Lese-Thread gibt das Gerät selbst frei, sobald read() zurückkehrt
                reader.stopped.set()
                self.lost = True
        return state + (", ausgefallen)" if self.lost else ")")


class Searcher(threading.Thread):
    """Listet fortlaufend auf und öffnet ausgefallene Kameras neu, alles in diesem Nebenthread.

    Der Hauptthread listet während des Laufs nie selbst auf, sonst bliebe offen, ob unter macOS
    der Nebenthread allein die neu angesteckte Kamera sieht.
    """

    def __init__(self, slots: list[Slot]):
        super().__init__(daemon=True)
        self.slots = slots
        self.captures = [s.reader.capture for s in slots]
        self.listed: list[live.CameraInfo] = []
        self.step = "Start"
        self.step_since = time.monotonic()

    def _begin(self, step: str) -> None:
        self.step, self.step_since = step, time.monotonic()

    def run(self) -> None:
        while True:
            try:
                self._search()
            except Exception as error:  # Spike: jeder Fehler ist ein Ergebnis
                log(f"Sucher: {self.step} wirft {error!r}")
            self._begin("Pause")
            time.sleep(LIST_INTERVAL_S)

    def _search(self) -> None:
        self._begin("Auflisten")
        listed = live.list_cameras()
        duration = time.monotonic() - self.step_since
        if duration > SLOW_CALL_S:
            log(f"Auflisten dauert {duration:.3f} s")
        if listed != self.listed:
            log("Liste geändert:" + "".join(f"\n    {c}" for c in listed))
            self.listed = listed
        for slot in self.slots:
            if slot.lost and time.monotonic() - slot.tried_at >= RETRY_OPEN_S:
                self._reopen(slot, listed)

    def _reopen(self, slot: Slot, listed: list[live.CameraInfo]) -> None:
        in_use = {s.info.unique_id for s in self.slots if not s.lost}
        for camera in listed:
            if not camera.is_usb or camera.name != slot.info.name or camera.unique_id in in_use:
                continue
            if self._index_held(slot, camera.index):
                continue
            slot.tried_at = time.monotonic()
            label = f"{slot.name} neu"
            log(f"{label}: öffne Index {camera.index}, ID {camera.unique_id}")
            self._begin(f"Öffnen von Index {camera.index}")
            capture = LoggedCapture(label, camera.index, live.open_capture(camera.index))
            log(
                f"{label}: open nach {time.monotonic() - self.step_since:.3f} s, "
                f"isOpened={capture.isOpened()}"
            )
            if not capture.isOpened():
                capture.release()
                continue
            self.captures.append(capture)
            reader = live._Reader(slot.name, capture)
            reader.start()
            self._begin(f"Anlauf von Index {camera.index}")
            try:
                frame = reader.wait_for(live.WARMUP_FRAMES, live.WARMUP_TIMEOUT_S)
            except CameraError:
                log(f"{label}: keine Bilder nach {live.WARMUP_TIMEOUT_S:.0f} s, gebe auf")
                reader.stopped.set()
                continue
            height, width = frame.image.shape[:2]
            log(f"{label}: liefert Bilder {width}x{height}, max={int(frame.image.max())}")
            with slot.lock:
                slot.reader, slot.info, slot.counted = reader, camera, reader.count
                slot.seen_at = slot.bright_at = time.monotonic()
                slot.lost = False
            write_image(folder / f"neu-{slot.name}-{datetime.now():%H%M%S}.png", frame.image)
            return

    def _index_held(self, slot: Slot, index: int) -> bool:
        """DirectShow in OpenCV führt offene Geräte prozessweit nach dem Index.

        Ein belegter Index ließe sich scheinbar öffnen, lieferte aber das Bild der anderen
        Kamera, und release() hielte diese an.
        """
        if sys.platform != "win32":
            return False
        holder = next((c for c in self.captures if c.index == index and not c.released), None)
        blocked = f"Index {index} noch durch {holder.label} belegt" if holder else ""
        if blocked and blocked != slot.blocked:
            log(f"{slot.name}: {blocked}, öffne nicht")
        slot.blocked = blocked
        return holder is not None


def open_slots() -> list[Slot]:
    cameras = live.select_cameras(live.list_cameras())
    slots = []
    for number, info in enumerate(cameras, start=1):
        name = f"cam{number}"
        log(f"{name}: Index {info.index}, {info.name}, ID {info.unique_id}")
        capture = LoggedCapture(name, info.index, live.open_capture(info.index))
        if not capture.isOpened():
            raise SystemExit(f"{name} lässt sich nicht öffnen. {live.ACCESS_HINT}")
        reader = live._Reader(name, capture)
        reader.start()
        slots.append(Slot(name, info, reader))
    for slot in slots:
        frame = slot.reader.wait_for(live.WARMUP_FRAMES, live.WARMUP_TIMEOUT_S)
        write_image(folder / f"start-{slot.name}.png", frame.image)
        slot.counted = slot.reader.count
        slot.seen_at = slot.bright_at = time.monotonic()
    return slots


def watch() -> None:
    slots = open_slots()
    searcher = Searcher(slots)
    searcher.start()
    try:
        while True:
            time.sleep(1)
            cameras = " ".join(slot.check() for slot in slots)
            listed = ", ".join(f"{c.index}:{c.unique_id}" for c in searcher.listed)
            busy = time.monotonic() - searcher.step_since
            stuck = f" | Sucher: {searcher.step} seit {busy:.1f} s" if busy > 2 else ""
            log(f"{cameras} | gelistet: {listed}{stuck}")
    except KeyboardInterrupt:
        log("Beende")
    finally:
        for slot in slots:
            slot.reader.stopped.set()
        for slot in slots:
            slot.reader.join(live.READ_TIMEOUT_S)
            if slot.reader.is_alive():
                log(f"{slot.name}: Lese-Thread hängt beim Beenden")


def main() -> None:
    folder.mkdir(parents=True, exist_ok=True)
    log(f"Logdatei: {(folder / 'log.txt').resolve()}")
    log(f"{platform.platform()}, Python {platform.python_version()}, OpenCV {cv2.__version__}")
    # Bleibt offen, damit auch ein Absturz in OpenCV oder im Treiber eine Spur hinterlässt
    faulthandler.enable(file=(folder / "absturz.txt").open("w"))
    try:
        watch()
    except Exception:
        log(traceback.format_exc())
        raise
    finally:
        log(f"Logdatei: {(folder / 'log.txt').resolve()}")


if __name__ == "__main__":
    main()
