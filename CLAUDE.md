# CLAUDE.md

Einrichtung, Befehle, Tests: siehe [README.md](README.md).

- Sprache in Code-Kommentaren, Meldungen, Doku und Commits: Deutsch, Bezeichner Englisch
- Design und Tasks: `.agents/changes/`
- Tests laufen ohne Kameras: `ReplaySource` mit `tests/fixtures/`, Fake-Capture für `LiveCameras`
- Fehler für den Nutzer: Unterklassen von `CameraError`, die CLI gibt sie ohne Stacktrace aus
- OpenCV meldet fehlende macOS-Freigabe nicht gesondert, daher steht der Hinweis in den Meldungen
