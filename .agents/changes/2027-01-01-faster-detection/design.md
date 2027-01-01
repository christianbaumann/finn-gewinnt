---
datetime: 2027-01-01T11:51:09+01:00
author: Christian Baumann
tags: [performance, vision, detection, ui]
---

# Treffer schneller anzeigen

## Ziel

Ein Dart ist schneller sichtbar und angesagt, die Dauerlast sinkt. Die Erkennung liefert dieselben Ergebnisse wie heute.

Ausgangsfrage war, ob sich dafür ein Umzug (von Teilen) nach Rust oder C/C++ lohnt: [nein](#python-bleibt).

**Nicht dabei:** Tempo des [3D-Darts](../2027-01-01-3d-dart-second-opinion/design.md).

## Ausgangslage

Weg vom Einstich bis zur Anzeige. Die Ansage nimmt denselben Weg, die Punkte einer Aufnahme kommen aber erst an ihrem Ende.

```text
Dart steckt
  └── Ruhe abwarten    Scene.update, QUIET_S     300 ms
  └── Erkennung        scene.recognize           174 ms
  └── Abfrage          live.js, POLL_MS          0-100 ms, im Mittel 50 ms
Treffer sichtbar                                 etwa 525 ms
```

Nicht enthalten: Kamera, Bildaufbau und etwa 50 ms Stille am Anfang der Ansagen.

Dazu kommt die Dauerlast: `Scene.update` braucht in Ruhe 37 ms je Bildsatz, bei 30 fps sind nur 33 ms Zeit.

## Messung

Mac (M4 Max), 2027-01-01, Median. Zeiten je Dart an den 70 Darts aus `data/turns-check`, Skript [`prototype/fast.py`](prototype/fast.py). **Unter Windows ist noch nichts gemessen.**

| | heute | OpenCV-Umbau |
|---|---|---|
| `Scene.update` in Ruhe | 37 ms | 5,5 ms |
| `recognize` | 174 ms | 85 ms |
| Nur die Achsen, je Kamera ein Thread | 55 ms | 30 ms |

- Mehr als die Hälfte der Rechenzeit von `recognize` liegt in `change_mask`, vor allem in `.max(axis=2)`. Danach folgt `_parts`, das je Fleck das ganze Bild durchsucht
- Der Umbau liefert bei allen 347 echten Darts dasselbe Ergebnis (`turns` 191, `turns-check` 70, `turns-check2` 86)
- Nicht gemessen: `recognize` als Ganzes mit Umbau und Threads, geschätzt 40 bis 50 ms

## Umsetzung

| Abschnitt | heute | nach PR 1 | nach PR 2, falls 0,2 s sicher sind |
|---|---|---|---|
| Ruhe abwarten | 300 ms | 300 ms | 200 ms |
| Erkennung | 174 ms | 40-50 ms | 40-50 ms |
| Abfrage, im Mittel | 50 ms | 15 ms | 15 ms |
| **Summe** | **525 ms** | **360 ms** | **260 ms** |

Die Werte nach PR 1 und PR 2 sind geschätzt.

### PR 1: Rechenzeit und Abfrage

```text
src/finn_gewinnt/
├── vision/dart_axis.py     # change_mask: Kanalmaximum mit cv2.split und cv2.max
│                           # _parts: Flecken aus connectedComponentsWithStats, Suche nur im Rechteck
├── vision/scene.py         # recognize: find_dart_axis je Kamera in einem Thread
└── web/static/live.js      # POLL_MS 100 -> 30
```

Die Reihenfolge der Kameras in `Recognition.axes` bleibt gleich, unabhängig davon, welcher Thread zuerst fertig ist.

### PR 2: Ruhezeit

1. [Bildserien](#bildserien) echter Würfe an der Scheibe aufnehmen, auch mit Hand im Bild und wackelndem Dart
2. Serien mit kleineren Werten für `QUIET_S` abspielen
3. Kleinsten Wert übernehmen, der keinen Wurf anders liest als 0,3 s. Gibt es keinen, bleibt es bei 0,3 s

Die heutigen Aufnahmen reichen dafür nicht: Sie enthalten je Dart nur das Bild davor und danach.

### Branches

- PR 1: `2027-01-01-faster-detection`
- PR 2: `2027-01-01-faster-detection-quiet`, ebenfalls von `main`. So wartet PR 1 nicht auf neue Würfe

Der [3D-Dart](../2027-01-01-3d-dart-second-opinion/design.md) ändert ebenfalls `scene.recognize` und `live.js`. PR 1 kommt am besten zuerst nach `main`.

## Vorher/Nachher

Ein Befehl vergleicht zwei Checkouts, "vorher" ist der Stand von `main` vor PR 1 als eigener Worktree:

```text
tools/time_detection.py --before <alter Checkout> [--turns <Ordner>]
├── alt und neu abwechselnd, je 3 Läufe, gleicher Rechner, gleiche Bilder
├── Rechenzeit    Scene.update in Ruhe, recognize je Dart
├── Anzeige       Bildfolge mit 30 fps -> Treffer im Browser, etwa 20 Würfe je Stand
└── Ergebnisse    Feld und Status je Dart alt = neu
```

- Anzeige: Zeit vom ersten Bild mit Dart bis zum sichtbaren Treffer, ohne Kameras. Sie belegt das eigentliche Ziel, bisher ist sie nur gerechnet
- Ausgabe: Median und langsamster Wert, vorher, nachher, Differenz
- Bilder aus `tests/fixtures`, da sie in Git liegen und so auch unter Windows da sind. Mit `--turns` zusätzlich `data/turns*`

## Bildserien

Ein Ordner je Dart unter `data/series/`, nicht in Git:

```text
data/series/<Zeit>/
├── cam1-0001.png ...   # volle Bilder, verlustfrei, fortlaufend je Bildsatz
├── cam1-empty.png ...  # leere Scheibe
└── meta.json           # wie von storage.save_frames, dazu:
                        #   "times": {"cam1": [Sekunden je Bild], ...}
                        #   "expected": Feld, null bei reiner Handbewegung
```

- `storage.save_frames` und `ReplaySource` bleiben unverändert. `ReplaySource` liefert keine Zeiten, sie kommen aus `meta.json`
- Aufnahme 5 s in den Speicher (etwa 1,2 GB), danach gekürzt auf 0,5 s vor der ersten bis 1 s nach der letzten Bewegung. Geschätzt 160 MB je Dart, 6 bis 7 GB für 40
- Stecken schon Darts, zeigt das erste Bild der Serie sie

## Abnahme PR 1

| Prüfung | Grenze |
|---|---|
| 347 echte Darts | gleiches Ergebnis wie vorher |
| `real-*`, `dart-*`, `synth-*` | weiter grün |
| `Scene.update` in Ruhe, Windows-Rechner, Median | unter 15 ms |
| `recognize`, Windows-Rechner, Median | unter 100 ms |
| Zeit bis zur Anzeige, Mac und Windows-Rechner, Median | mindestens 100 ms kürzer |

Die Zeitgrenzen sind ohne Windows-Messung gesetzt. Werden sie verfehlt, dort profilieren und neu entscheiden.

Von Hand nötig: die Messung am Windows-Rechner (PR 1) und die Würfe für die Bildserien (PR 2).

## Key Decisions

### Python bleibt

- **Decision:** Kein Rust oder C/C++ für den heutigen Code
- **Reason:** Die Zeit geht an zwei ungünstigen NumPy-Stellen verloren, nicht an Python selbst. Nach PR 1 wären höchstens noch die 40 bis 50 ms der Erkennung zu holen
- **Trade-offs:** Dieser Rest bleibt liegen. Nativer Code hieße zweite Sprache, Compiler in der CI, eigene Pakete für Windows und Mac und mehr Aufwand im Installer. Offen bleibt er für den 3D-Dart: `overlap` läuft dort etwa 1640-mal je Dart in vielen kleinen Schritten ([`prototype/fit.py`](prototype/fit.py)). Zuerst kämen aber ein einfacheres Dartmodell und die Suche ab den vorhandenen Achsen

### OpenCV und Threads

- **Decision:** `change_mask` und `_parts` auf OpenCV umstellen, dazu in `recognize` je Kamera ein Thread
- **Reason:** Gleiche Ergebnisse ohne neue Abhängigkeit, der Umbau senkt auch die Dauerlast
- **Trade-offs:** `recognize` wird durch die Threads etwas komplexer. Verworfen: nur der Umbau, etwa 40 ms langsamer

### Häufiger abfragen

- **Decision:** `POLL_MS` von 100 auf 30
- **Reason:** Eine Zeile, der Server läuft lokal
- **Trade-offs:** Gut dreimal so viele Abfragen. Verworfen: Der Server meldet Änderungen selbst (SSE, Long Polling). Das spart im Mittel nur etwa 15 ms mehr und braucht Sonderfälle für Moduswechsel und Beenden

### Ruhezeit erst nach Messung ändern

- **Decision:** `QUIET_S` bleibt bei 0,3 s, bis Bildserien einen kleineren Wert belegen. Eigener PR
- **Reason:** Größter Anteil an der Wartezeit, aber auch das größte Risiko: Zu früh ausgewertet, wackelt der Dart noch oder die Hand ist im Bild
- **Trade-offs:** Der Gewinn kommt später und braucht neue Würfe. Verworfen: sofort 0,2 s und beim Spielen beobachten, dauerhaft 0,3 s

### Vorher und nachher mit einem Werkzeug

- **Decision:** `tools/time_detection.py` misst beide Stände abwechselnd, auch die Zeit bis zur Anzeige im Browser
- **Reason:** Last und Temperatur treffen beide Stände gleich, und unter Windows reicht ein Befehl
- **Trade-offs:** Ein Werkzeug mehr. Die Zeit der Kameras selbst fehlt in der Messung

## Verweise

- [Zeit je Dart, bisherige Messungen](../../../docs/genauigkeit.md#zeit-je-dart)
- [Design der Darterkennung](../2026-12-29-dart-detection/design.md)
- [3D-Dart als zweite Messung](../2027-01-01-3d-dart-second-opinion/design.md)
