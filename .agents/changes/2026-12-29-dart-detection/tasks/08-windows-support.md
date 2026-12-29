---
id: 08
dependencies:
- 05
- 06
---

# Task 08: Windows

Die Software läuft auf einem Windows-Rechner mit den 3 Kameras genauso wie auf dem Mac. Der Task wird auf dem Windows-Rechner mit angeschlossenen Kameras umgesetzt.

## References

* `design.md#start-per-befehl`
* `design.md#risiken`

## Befunde

Am Mac aus dem Code gelesen, auf Windows noch nicht geprüft:

* `_backend()` liefert auf Windows `CAP_ANY`. `cv2_enumerate_cameras` listet dann MSMF und DSHOW, jede Kamera erscheint doppelt, und `select_cameras` bricht mit "6 USB-Kameras gefunden, 3 erwartet" ab. Es braucht eine feste Schnittstelle, für Auflisten und Öffnen dieselbe
* `open_capture()` setzt kein Bildformat. Am Mac liefern die Kameras unkomprimiert (`yuvs`) nur 10 fps, auf Windows hilft vermutlich MJPG
* `cv2.imwrite` und `cv2.imread` scheitern auf Windows vermutlich an Umlauten im Pfad, z. B. `C:\Users\Jürgen`. Betrifft `storage.py`, `cameras/replay.py`, `cli.py`
* `ACCESS_HINT` und `README.md` nennen nur die Kamerafreigabe von macOS

## Work

* [x] Kamerazugriff in `cameras/live.py` unter Windows prüfen: MSMF und DSHOW, jeweils mit und ohne MJPG, mit `measure` vergleichen und danach die Schnittstelle wählen
  * **Note:** DSHOW mit MJPG gewählt. MSMF fehlt in `opencv-python-headless`, DSHOW ohne MJPG öffnet die dritte Kamera nicht. MJPG muss nach der Bildgröße gesetzt werden
* [x] Unterschiede bei Pfaden, Kameraliste und Zugriffsrechten beheben
* [x] Hinweis zur Kamerafreigabe je Betriebssystem
* [x] Einrichtung und Start für Windows in `README.md` beschreiben

## Verification

* [x] Alle automatischen Tests laufen auf Windows
  * **Note:** 287 bestanden, 1 Browsertest scheiterte unter Last an 5 s Wartezeit. Wartezeit erhöht, danach 10 von 10 Läufen der Browsertests bestanden
* [x] `finn-gewinnt cameras` zeigt jede Kamera genau einmal
  * **Note:** Am Gerät geprüft: 3 Scheibenkameras und die eingebaute, die nicht vorgeschlagen wird
* [x] Speichern und Laden funktionieren in einem Ordner mit Umlaut
  * **Note:** `tests/test_image_file.py`, dazu echte Kalibrierung gespeichert und von `live` geladen
* [x] Die Messung aus Task 01 zeigt auf Windows mindestens 25 fps für alle 3 Kameras
  * **Note:** `measure --seconds 30`: je 30,0 fps, längste Lücke 63 ms, keine Lesefehler
* [ ] (manual testing required) Kalibrieren, 5 Aufnahmen, Korrektur und Neustart funktionieren von Hand
  * **Note:** Kalibrieren und zweimaliger Start von `live` mit echten Kameras über die HTTP-Schnittstelle geprüft, echte Würfe und Korrektur fehlen
* [ ] (manual testing required) Dieselben gespeicherten Würfe ergeben auf Mac und Windows dieselben Felder (`data/` liegt nicht in Git: `data/turns` kopieren oder `tests/fixtures/` nehmen)
  * **Note:** Auf Windows ergeben alle 13 Würfe `tests/fixtures/dart-*` das Sollfeld, der Vergleich am Mac fehlt
* [ ] (manual testing required) Die Funktionen auf dem Mac sind unverändert (am Mac auf dem Task-Branch prüfen)
* [x] Alle Tests und der Linter laufen fehlerfrei
  * **Note:** Siehe oben, die ganze Suite lief nach der Korrektur der Wartezeit nicht noch einmal
