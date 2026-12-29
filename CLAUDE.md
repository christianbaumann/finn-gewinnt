# CLAUDE.md

Einrichtung, Befehle, Tests: siehe [README.md](README.md).

- Sprache in Code-Kommentaren, Meldungen, Doku und Commits: Deutsch, Bezeichner Englisch
- Design und Tasks: `.agents/changes/`
- Tests laufen ohne Kameras: `ReplaySource` mit `tests/fixtures/`, Fake-Capture für `LiveCameras`
- Fehler für den Nutzer: Unterklassen von `CameraError`, die CLI gibt sie ohne Stacktrace aus
- OpenCV meldet fehlende macOS-Freigabe nicht gesondert, daher steht der Hinweis in den Meldungen
- `vision/scene.py`: Schwellwerte sind an `tests/fixtures/dart-*` gemessen, die Folgen baut `tests/sequence.py`
- `dart_axis.py`: am Scheibenrand ragt bewegter Hintergrund ins Bild, daher zuerst bis `TIP_RADIUS_MM` suchen, nur ohne Fund auf der ganzen Scheibe und zuletzt knapp daneben (`EDGE_MARGIN_PX`)
- Kameras immer über die unique ID ansprechen, nie den Index vorgeben oder speichern
- Welche Kamera welche Kalibrierung hat, entscheidet der Bildabgleich (`match_cameras`), nicht die gespeicherte ID; dessen Schwellwerte sind an `tests/fixtures/dart-*` gemessen
- Scheibenmaße meinen die Drahtmitte (gemessen), nicht die Normmaße; Änderungen gegen `tests/fixtures/throw-01/calibration.json` prüfen
- Live und Wiedergabe erkennen über `vision.scene.recognize` mit den Kameras aus `Shot.changed` und der leeren Scheibe aus `Shot.empty` (blendet steckende Darts aus); Aufnahmen speichern beides und das volle Bild, sonst weicht die Wiedergabe ab
- `ImageLine` und `BoardLine`: der zweite Punkt ist das sichtbare Spitzenende, `locate` entscheidet damit bei widersprüchlichen Linien
