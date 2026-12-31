---
datetime: 2026-12-31T15:31:10+01:00
author: Christian Baumann
tags: [vision, detection, tests, fixtures, git]
---

# Falsch gelesene Würfe korrigieren

## Ziel

Die 8 Fehlwürfe aus `585a7a6` und `0d8de0a` richtig erkennen und als Regressionstests behalten. Alle übrigen Bilder und JSONs aus `tests/fixtures/corrected/` löschen, auch aus dem Git-Verlauf.

**Nicht dabei:** schwarze Bilder von cam1, siehe [Backlog](../../../backlog.md#kamera-liefert-nur-schwarze-bilder).

## Ausgangslage

`corrected/`: 7 Aufnahmen, 16 Darts (8 falsch, 8 richtig erkannt), 117 PNG, 112 MB. Kein Test nutzt den Ordner. Alle 8 Fehler treten mit dem aktuellen Code weiter auf.

| # | Aufnahme `20261231-…`, Eintrag in `darts` | Soll | Erkannt | Befund | Gruppe |
|---|---|---|---|---|---|
| 1 | `122051-012`, 1 | 18 | 1 | Schnittpunkt knapp jenseits des Drahts | Achse |
| 2 | `122051-012`, 2 | 14 | 9 | Achse in cam3 liegt auf den Flights | Nachbar |
| 3 | `122321-017`, 1 | 5 | nichts | Schaft in cam2 verdeckt, dort keine Achse | Nachbar |
| 4 | `122406-019`, 1 | D7 | 16 | Schnittpunkt knapp jenseits des Drahts | Achse |
| 5 | `124303-001`, 3 | 16 | 7 | Achsen widersprechen sich, cam3 schief | Achse |
| 6 | `124547-009`, 2 | 0 | 7 | kein neuer Dart, nur der steckende hat sich bewegt | bewegt |
| 7 | `125505-039`, 3 | 13 | T13 | Achse in cam2 liegt auf den Flights | Nachbar |
| 8 | `130146-050`, 3 | 5 | 20 | Schnittpunkt knapp jenseits des Drahts, Nachbar steckt dicht daneben | Achse |

- Bei 1 bis 4 war cam1 schwarz, es zählen nur cam2 und cam3
- Verlässlich ist nur das Feld. Der angeklickte Punkt ist ungenau, bei 7 liegt er mehrere cm neben dem Dart

## Korrektur

Ansatzpunkte im Ablauf der Erkennung:

```text
scene.recognize
├── find_dart_axis je Kamera        dart_axis.py
│   ├── _without_stuck_darts
│   ├── _dart_pixels                <- Nachbar: Schaft statt Flight-Rest
│   └── _fit                        <- Achse: dünne Stahlspitze einbeziehen
├── (neu) nur bewegter Dart?        <- bewegt: keine Achsen, kein Treffer
└── locate                          unverändert
```

| Gruppe | Würfe | Vermutung |
|---|---|---|
| Achse | 1, 4, 5, 8 | Die Spitze ist in mehreren Bildern sichtbar, die Achse endet teils schon am Barrel. Kleine Richtungsfehler verschieben den Schnittpunkt über den Draht |
| Nachbar | 2, 3, 7 | Ein steckender Dart verdeckt den Schaft, übrig bleibt ein Rand der Flights |
| bewegt | 6 | Verändert hat sich nur die Umgebung eines steckenden Darts |

Noch nicht erprobt, ob das für alle 8 reicht. Am unsichersten: 2 und 3 mit nur 2 Kameras.

Nr. 6: Ohne Achsen meldet `Scene` schon heute `Unrecognized`. Der Nutzer ergänzt dann Abpraller oder Treffer.

## Testdaten

```text
tests/fixtures/
├── corrected/              # entfällt
└── real-<fall>-<n>/        # je Fehlwurf ein Ordner, <fall> englisch wie bei synth-*
    ├── cam{1,2,3}-{before,after,empty}.png   # volle Bilder, unverändert
    └── meta.json           # Kalibrierung und nur dieser Dart
```

- 69 Dateien aus `corrected/` bleiben als Inhalt erhalten, 64 statt 112 MB
- Aufbau wie [`test_synthetic.py`](../../../tests/test_synthetic.py), geprüft wird das Feld
- Nr. 6: `"confirmed": null` heißt schon heute "gelöschter Treffer", der Test erwartet dann keinen Treffer

## Abnahme

| Prüfung | Grenze |
|---|---|
| `real-*` | richtig, sonst `xfail` mit Ursache |
| `data/turns`, `turns-check`, `turns-check2` mit `evaluate` | mindestens 184 + 69 + 85 = 338 von 347 |
| Falsche Treffer mit "sicher" | 0 |
| `dart-*`, `synth-*` | weiter grün |

Ergebnis als Abschnitt in [`genauigkeit.md`](../../../docs/genauigkeit.md).

## Git-Verlauf

Andere gelöschte Bilder gibt es im Verlauf nicht. Entfernt sind 36 Bildinhalte und 7 `meta.json`, 40 MB. Das Repo sank von 148 auf 113 MiB.

Der Verlauf wird zuerst bereinigt, die Korrektur beginnt danach auf dem sauberen `main`:

```text
main lokal: real-* und Tests (xfail) anlegen, corrected/ löschen, noch kein Push
  └─ Mirror-Klon als Sicherung
      └─ git filter-repo: 36 Blobs entfernen
          └─ prüfen: Dateistand von main gleich, Blobs weg, real-* vollständig
              └─ Rückfrage beim Nutzer
                  └─ installer.yml abschalten
                      └─ Force-Push main und Tag v0.1.0
                          └─ installer.yml wieder einschalten, alle Klone neu
                              └─ Feature-Branch: korrigieren, xfail je Wurf entfernen, PR
```

- Neue Hashes für alle Commits ab `585a7a6`, auch für den Tag `v0.1.0`. Die ältere Historie bleibt gleich
- Ein Tag-Push startet [`installer.yml`](../../../.github/workflows/installer.yml), daher vorher abschalten. Die veröffentlichte `finn-gewinnt-setup.exe` bleibt
- Den Windows-Klon neu anlegen, sonst kann ein Push den alten Verlauf zurückbringen

## Key Decisions

### Umfang

- **Decision:** alle 8 Würfe, auch "nichts erkannt" (3), falscher Ring (7) und Abpraller (6)
- **Reason:** Jeder hat ein falsches Ergebnis, 3 und 7 teilen die Ursache mit 2
- **Trade-offs:** 6 braucht eine eigene Regel. Verworfen: nur die Würfe mit falscher Zahl

### Nicht lösbare Fälle

- **Decision:** Test mit `xfail(strict=True)` und Ursache, Liste an den Nutzer vor dem Merge
- **Reason:** Der Fall bleibt sichtbar und meldet sich, sobald er gelöst ist
- **Trade-offs:** Womöglich werden nicht alle 8 richtig. Verworfen: Schwellwerte auf die 8 Würfe trimmen (schadet echten Würfen), Bilder löschen

### Maßstab

- **Decision:** echte Würfe, `dart-*` und `synth-*`
- **Reason:** Echte Würfe zählen, die Daten liegen vor
- **Trade-offs:** Schwierige künstliche Lagen bleiben weitgehend ungeprüft. Die großen Sätze (9,6 GB je Startwert) nur bei einem größeren Umbau neu erzeugen

### Nur bewegter Dart

- **Decision:** `Unrecognized` statt Treffer
- **Reason:** Ein verdeckter echter Dart geht nicht still verloren
- **Trade-offs:** Der Nutzer muss den Abpraller selbst eintragen, `evaluate` zählt ihn weiter als falsch. Verworfen: automatisch 0, ganz ignorieren

### Bilder

- **Decision:** volle Bilder je Fehlwurf
- **Reason:** Hintergrund und Rauschen bleiben wie bei der Aufnahme
- **Trade-offs:** 64 MB im Repo. Verworfen: Umgebung schwärzen wie bei `synth-*`, das Ergebnis könnte abweichen

### Soll

- **Decision:** nur das Feld prüfen, der Klickpunkt dient höchstens der Diagnose
- **Reason:** Der Klickpunkt ist zu ungenau
- **Trade-offs:** Ein falscher Punkt im richtigen Feld fällt nicht auf. Verworfen: Einstiche nachmessen

### Verlauf umschreiben

- **Decision:** ja, Force-Push erst nach erneuter Rückfrage
- **Reason:** Gelöschte Bilder sollen das Repo nicht dauerhaft vergrößern. Keine Forks, `main` nicht geschützt
- **Trade-offs:** neue Hashes, Tag zieht um, Klone neu anlegen. GitHub kann alte Commits noch eine Weile über ihren Hash ausliefern. Verworfen: nur normal löschen

### Reihenfolge

- **Decision:** Testdaten umziehen und Verlauf bereinigen, bevor der Feature-Branch entsteht
- **Reason:** GitHub behält zu jedem PR eine feste Referenz (`refs/pull/<n>/head`). Ein Branch vom alten `main` hielte die gelöschten Bilder darüber erreichbar
- **Trade-offs:** Der Umzug geht ohne PR direkt auf `main`, die 8 Tests stehen bis zur Korrektur auf `xfail`. Verworfen: erst nach dem Merge bereinigen

## Abweichungen bei der Umsetzung

- **Achse:** Ursache war nicht das Ende am Barrel. Schmale Flightränder am hinteren Ende drehten die Linie, sie entfallen jetzt bei Widerspruch zur Linie davor
- **Nachbar:** Nr. 7 bleibt ungelöst, die Achse in cam3 liegt etwa 6 px schief
- **bewegt:** Die Live-Ansicht zeigt `Unrecognized` nicht an, ein verdeckter echter Dart fehlt also ohne Hinweis in der Liste
- **Git-Verlauf:** zusätzlich 7 `meta.json` entfernt, Task 01 lief bis zur Bereinigung auf einem lokalen Branch
