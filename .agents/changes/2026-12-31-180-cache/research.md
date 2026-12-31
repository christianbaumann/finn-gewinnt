# 180 spricht trotz "Echte Aufnahme" die KI-Stimme

- Alle Apps (`web/app.py`, `live_app.py`, `assign_app.py`, `no_cameras_app.py`) liefern Skripte ohne `Cache-Control`; der Browser darf sie nach `Last-Modified` schätzungsweise frisch halten und lädt beim Neuladen nur die Seite nach
- Folge: neue `live.html` mit Auswahl, altes `calls.js` spielt `ansagen/180.mp3`
- Server und `calls.js` selbst sind in Ordnung: frisches Browserprofil spielt die Aufnahme
- Nachgestellt in headless Chromium: altes Skript laden, Datei ersetzen, neu laden
- Bereits zwischengespeicherte Skripte behebt erst ein hartes Neuladen
