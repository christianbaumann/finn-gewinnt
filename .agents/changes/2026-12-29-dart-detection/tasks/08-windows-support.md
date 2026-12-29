---
id: 08
dependencies:
- 05
- 06
---

# Task 08: Windows

Die Software läuft auf einem Windows-Rechner mit den 3 Kameras genauso wie auf dem Mac. Der Task wartet, bis der Rechner verfügbar ist.

## References

* `design.md#start-per-befehl`
* `design.md#risiken`

## Work

* [ ] Kamerazugriff in `cameras/live.py` unter Windows prüfen, passende OpenCV-Schnittstelle wählen
* [ ] Unterschiede bei Pfaden, Kameraliste und Zugriffsrechten beheben
* [ ] Einrichtung und Start für Windows in `README.md` beschreiben

## Verification

* [ ] Alle automatischen Tests laufen auf Windows
* [ ] Die Messung aus Task 01 zeigt auf Windows mindestens 25 fps für alle 3 Kameras
* [ ] Kalibrieren, 5 Aufnahmen, Korrektur und Neustart funktionieren von Hand
* [ ] Dieselben gespeicherten Würfe ergeben auf Mac und Windows dieselben Felder
* [ ] Die Funktionen auf dem Mac sind unverändert
* [ ] Alle Tests und der Linter laufen fehlerfrei
