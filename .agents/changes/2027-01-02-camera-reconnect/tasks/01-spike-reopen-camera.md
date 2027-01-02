---
status: blocked
id: 01
dependencies: []
---

# Task 01: Spike: Kamera am echten Gerät neu öffnen

**Ergebnis:** Belegt ist, ob ein laufender Prozess eine abgezogene und wieder angesteckte Kamera auflisten und öffnen kann, während die anderen zwei streamen. Davon hängt ab, ob Task 03 eine einzelne Kamera neu öffnet oder alle 3.

## References

* `../design.md#offene-risiken`, `../design.md#nur-die-ausgefallene-kamera-neu-öffnen`
* `src/finn_gewinnt/cameras/live.py`: `list_cameras`, `LiveCameras`, `_Reader`, `open_capture`
* Neu: `tools/reconnect_spike.py`, Ergebnis in `../spike.md`
* Feature-Dateien: keine

## Work

* [x] Skript in `tools/reconnect_spike.py`: 3 Kameras öffnen, je Sekunde Bildzahl und aufgelistete Kameras ausgeben, eine ausgefallene in einem Nebenthread neu suchen und öffnen

  **Note:** Branch `task/2027-01-02-camera-reconnect-01` (d3f15c3), nur mit Fake-Capture geprüft. Blockiert: Lauf am Windows-Rechner durch den Nutzer.
* [ ] Mit dem Nutzer am Windows-Rechner laufen lassen (abziehen, am selben und an einem anderen Anschluss anstecken), wenn möglich auch am Mac
* [ ] Ergebnis je Betriebssystem in `../spike.md`: Auflisten, Öffnen, Verhalten von `read()` und `release()` am abgezogenen Gerät

## Verification

* [ ] `spike.md` beantwortet je getestetem Betriebssystem: neue Kamera sichtbar, neu geöffnet, andere zwei ohne Unterbrechung
* [ ] Nicht getestete Systeme sind als solche genannt
* [ ] Bei Misserfolg sind Design und Task 03 auf "alle 3 schließen" angepasst, bevor 03 beginnt
