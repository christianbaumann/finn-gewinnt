---
id: 03
dependencies:
- 01
- 02
---

# Task 03: Ausgefallene Kamera neu verbinden

**Ergebnis:** Eine in `live` ausgefallene oder schwarze Kamera kommt ohne Neustart zurück, auch an einem anderen USB-Anschluss, und zählt ab der nächsten leeren Scheibe.

## References

* `../design.md#ablauf`, `../design.md#schnittstellen`, `../design.md#key-decisions`, `../spike.md`
* `src/finn_gewinnt/cameras/live.py`: `LiveCameras`, `suggest_cameras`, `find_camera`
* `src/finn_gewinnt/cli.py`: `_play`; `vision/calibration.py`: `align`; `storage.py`: `load_calibrations`, `load_references`, `save_camera_ids`
* `src/finn_gewinnt/web/server.py`: `serve_live`; `web/session.py`: `LiveSession`; `web/static/live.js`: `showBlack`
* `tests/`: `test_live.py`, `test_live_start.py`, `test_session.py`, `test_browser.py`
* `docs/bedienung.md`, `CLAUDE.md` (Hinweise)
* Feature-Dateien: keine

## Work

* [ ] `LiveCameras.reconnect(ids, accepts, found)` ersetzt den Aufruf von `survive_loss()` in `_play` und schließt ihn ein
* [ ] Ausfall: 2 s ohne Bild oder 5 s nur schwarz, dann Gerät freigeben und in eigenem Thread alle 5 s suchen
* [ ] Kandidaten sind nicht geöffnete USB-Kameras, angenommen wird nur, wessen Bild `accepts` besteht, sonst wieder freigeben
* [ ] `accepts` liest die Kalibrierung je Versuch neu aus `data/` und prüft mit `align`
* [ ] Neue unique ID speichern und über `LiveSession.set_camera_id` in die laufende Sitzung geben
* [ ] `close()` beendet auch die Suche
* [ ] Balkentext: "cam1 ist ausgefallen und zählt nicht, wird neu verbunden."
* [ ] Doku und `CLAUDE.md` nachführen, `tools/reconnect_spike.py` löschen

## Verification

* [ ] Fake-Capture fällt aus und erscheint wieder (gleiche und neue unique ID): `read()` liefert wieder ihre Bilder
* [ ] 5 s schwarz führt zum Neuöffnen, kürzer nicht
* [ ] Ein unpassendes Bild wird abgelehnt, die Suche läuft weiter
* [ ] Die anderen Kameras liefern während der Suche ununterbrochen
* [ ] Nach neuer ID nennen Sitzung, gespeicherte Aufnahme und `meta.json` der Kalibrierung diese ID
* [ ] `measure`, `snapshot` und die Kalibrierung verhalten sich unverändert
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
* [ ] Handtest am Windows-Rechner: Kamera im Spiel abziehen und anstecken

## Notes

* OpenCV 4.14 (`cap_dshow.cpp`, Quelltext, nicht am Gerät belegt): DirectShow führt offene Geräte prozessweit nach Index. Einen belegten Index zu öffnen liefert den Stream der anderen Kamera, `release()` stoppt sie. Unter Windows belegte Indizes nie öffnen, auch den eines hängenden `_Reader`. Fehlt im Design.
* Ebenfalls aus dem Quelltext: Öffnen bei weniger angeschlossenen Kameras kann eine gesunde mit höherem Index stoppen.
* `docs/bedienung.md` sagt seit Task 02 "Kommt sie nicht zurück, neu starten": anpassen.
* Neukalibrieren einer ausgefallenen Kamera zeigt ein Schwarzbild und danach "Die Drähte passen nicht zu den Klicks". Gespeichert wird nichts (`tests/test_calibration.py`).
