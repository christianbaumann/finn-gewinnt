# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Einrichtung, Befehle, Tests: siehe [README.md](README.md).

Einzelne Tests (die ganze Suite läuft etwa 3 Minuten):

```sh
uv run pytest tests/test_scene.py
uv run pytest -k <Teil des Testnamens>
```

## Aufbau (`src/finn_gewinnt/`)

- Ablauf live: `FrameSource` (`cameras/`) → `vision.scene.Scene.update` → Ereignis `NewDart` / `Unrecognized` / `DartsPulled` → `web.session.LiveSession` (eigener Thread, hält `domain.turn.Turn` und im Spiel ein `domain.match.Match`) → `web.live_app`
- Simulation: `LiveSession(source=None)` ohne Thread und Erkennung, Darts nur über die Endpunkte, der Zustand meldet `simulated`
- Erkennung je Dart: `dart_axis` (Achse je Kamerabild) → `Calibration.to_board` → `locate` (Schnittpunkt in Scheiben-mm) → `domain.board.score_at`
- `domain/`: Scheibe, Wertung und Spiele, ohne Kamera und Web; `match.py` hat das Gemeinsame (Spieler, Legs, Aufnahmen, Rückgängig), je Spielart ein Modul (501: `x01.py`, `checkout.py`, `statistics.py`); ein Spiel hält nur Einstellungen und Aufnahmen, der Stand wird daraus berechnet
- Neue Spielart: `domain/<type>.py` (Unterklasse von `Match`), Zeile in `domain/games.py`, `web/games/<type>.py` (`state`, `announce`, `result`), `web/static/games/<type>.js` (`registerGame`) mit Script-Zeile in `live.html`, eigene `tests/test_<type>*.py` (Browser-Helfer in `tests/browser.py`)
- `web/static/`: nur `live.js` fragt `/api/state` ab und meldet jeden Stand als Ereignis `state`, weitere Skripte (`game.js`, `result.js`, `calls.js`) hören darauf, `games/*.js` liefern je Spielart Einstellungen, Spielstand und Ergebnis, `players.js` pflegt die gespeicherten Spieler
- `storage.py` speichert Kalibrierung und Aufnahmen so, dass `ReplaySource` sie liest; `accuracy.py` wertet sie erneut aus
- `game_storage.py`: Spieler und Spiele als JSON unter `data/`; jede Zuweisung an `LiveSession._game` speichert das Spiel
- Verlauf: `domain/history.py` rechnet je Aufruf aus allen beendeten Spieldateien, Werte je Spielart in `VALUES` und in `static/history.js` (`typeValues`)
- Ansagen: `web/games/<type>.py` leitet sie aus altem und neuem `Standing` ab, Gemeinsames in `web/calls.py` (`LiveSession._announcing` um jede Änderung am Spiel), Ausfall und Rückkehr einer Kamera (`Scene.black`) auch ohne Spiel (`LiveSession._report_black`), `static/calls.js` spielt sie ab (bei der 180 wahlweise eine echte Aufnahme)
- `desktop.py`: Einstieg der installierten App (`python -m finn_gewinnt.desktop`), ruft `cli start` in `%LOCALAPPDATA%\finn-gewinnt` auf, setzt `FINN_GEWINNT_INSTALLED=1`, öffnet den Browser, Log in `log\`
- `web/version_app.py`: `/api/version` fragt GitHub nur mit `FINN_GEWINNT_INSTALLED`, je Programmlauf einmal; `static/version.js` zeigt Version und Link
- `web/app.py` (Kalibrierung) läuft allein (`web`) und in `live` zur Neukalibrierung einer oder aller Kameras; `web/server.py` verdrahtet
- `start` (`cli.py`) ist eine Schleife: je Modus ein eigener Server auf demselben Port; `GET /api/mode` (`web/mode_app.py`) nennt den laufenden, `static/mode.js` wartet auf den nächsten und lädt neu
- Nur unter `start` beendet `POST /api/mode` den Server mit dem Wechsel zwischen Simulation und Kamerabetrieb; ohne Kameras läuft `web/no_cameras_app.py`; die Simulation speichert unter `data/simulation/`
- `tools/installer/`: Windows-Installer, `build.py` (eingebettetes Python mit Prüfsumme, Abhängigkeiten aus `uv.lock`) und `finn-gewinnt.iss`; `.github/workflows/installer.yml` baut und prüft ihn, am Mac geht nur `--stage-only`. `make_icon.py` erzeugt aus `icon.svg` beide `.ico`
- `tools/synth/`: künstliche Testwürfe, Rendern mit `uv run --group synth`, Befehle in [docs/bedienung.md](docs/bedienung.md#künstliche-testsätze); ohne die Gruppe werden die Rendertests übersprungen

## Hinweise

- `tests/test_recorded.py` wertet die Würfe über `tools/record.py` aus, also ohne Bild der leeren Scheibe
- `tests/fixtures/real-*`: falsch gelesene echte Würfe mit vollen Bildern, geprüft in `tests/test_real.py`; noch nicht lösbare Würfe dort als `xfail(strict=True)` mit Ursache
- `resources/`: fremde Projekte als Referenz, nicht Teil dieses Codes
- Sprache in Code-Kommentaren, Meldungen, Doku und Commits: Deutsch, Bezeichner Englisch
- Design und Tasks: `.agents/changes/`
- Ansage-Namen kommen aus `CALLS` in `tools/cut_calls.py`, `web/calls.py` und `web/games/` verwenden dieselben; die MP3 in `web/static/ansagen/` liegen in Git, Stimme `bm_george` ([docs/ansagen.md](docs/ansagen.md))
- `tools/speak_calls.py` hat eigene Abhängigkeiten im Skriptkopf: `uv run tools/speak_calls.py` (ohne `python`)
- Jede App unter derselben Adresse ruft `web.app.revalidate` auf, sonst läuft im Browser nach einem Update das alte Skript
- Echte Aufnahmen der 180 liegen in `web/static/ansagen-echt/` in Git, die Liste steht in `static/calls.js`
- Tests laufen ohne Kameras: `ReplaySource` mit `tests/fixtures/`, Fake-Capture für `LiveCameras`
- Fehler für den Nutzer: Unterklassen von `CameraError`, die CLI gibt sie ohne Stacktrace aus
- OpenCV meldet fehlende macOS-Freigabe nicht gesondert, daher steht der Hinweis in den Meldungen
- `vision/scene.py`: Schwellwerte sind an `tests/fixtures/dart-*` gemessen, die Folgen baut `tests/sequence.py`
- `dart_axis.py`: am Scheibenrand ragt bewegter Hintergrund ins Bild, daher zuerst bis `TIP_RADIUS_MM` suchen, nur ohne Fund auf der ganzen Scheibe und zuletzt knapp daneben (`EDGE_MARGIN_PX`, ohne Fleck ab `MIN_PART_PX` in der Scheibe `CLEAR_BOARD_MARGIN_PX`); erst wenn keine Weite etwas findet, zählt der Schaft vor einem kleinen Rest, der das Ziel erreicht
- `dart_axis.py`: bei schrägem Fleck geben mindestens 2 Stücke in Dartrichtung davor die Richtung (`_barrel_ahead`), bei kurzem Schaft vor einer breiten Stelle zählt nur das Stück davor (`_shaft_slices`); beides ist nur an `real-beside-stuck-3` belegt, ohne Reserve ([docs/genauigkeit.md](docs/genauigkeit.md#achsen-a))
- Windows: Auflisten und Öffnen über DSHOW (MSMF fehlt in `opencv-python-headless`), MJPG erst nach der Bildgröße setzen, sonst öffnet die dritte Kamera nicht
- Bilder nur über `image_file.py` lesen und schreiben, `cv2.imread`/`imwrite` scheitern unter Windows an Umlauten im Pfad; Ruff verbietet beide (`TID251`)
- Kameras immer über die unique ID ansprechen, nie den Index vorgeben oder speichern
- Welche Kamera welche Kalibrierung hat, entscheidet der Bildabgleich (`match_cameras`), nicht die gespeicherte ID; dessen Schwellwerte sind an `tests/fixtures/dart-*` gemessen
- Scheibenmaße meinen die Drahtmitte (gemessen), nicht die Normmaße; Änderungen gegen `tests/fixtures/throw-01/calibration.json` prüfen
- Live und Wiedergabe erkennen über `vision.scene.recognize` mit den Kameras aus `Shot.changed` und der leeren Scheibe aus `Shot.empty` (blendet steckende Darts aus); Aufnahmen speichern beides und das volle Bild, sonst weicht die Wiedergabe ab
- `scene.recognize` durchsucht Kameras ohne Achse ein zweites Mal mit `RETRY_DIFF_THRESHOLD`, ein so gefundener Treffer ist höchstens "knapp"; `detect` und `tools/record.py` rufen ebenfalls `recognize`
- `scene.recognize` liefert weder Achsen noch Treffer, wenn sich nur ein steckender Dart bewegt hat (`_only_moved`, braucht `Shot.empty`); `Scene` meldet `Unrecognized`
- Dartrichtung: `Calibration.dart_direction` schätzt sie aus der Homographie. `dart_axis.py` bestimmt damit das Spitzenende (nicht über die Breite der Flights) und verwirft Flecken und Linien, die mehr als etwa 70° abweichen
- `ImageLine` und `BoardLine`: der zweite Punkt ist das sichtbare Spitzenende, `locate` entscheidet damit bei widersprüchlichen Linien
