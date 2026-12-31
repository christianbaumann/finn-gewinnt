---
datetime: 2026-12-31T09:37:17+01:00
author: Christian Baumann
tags: [darts, ui, start, calibration, simulation]
---

# Eine Oberfläche, ein Startbefehl, Simulation

## Ziel

`uv run finn-gewinnt start` führt durch alles in einer Oberfläche: kalibrieren, spielen, neu kalibrieren. Eine Simulation macht 501 ohne Scheibe testbar: Klick auf die gezeichnete Scheibe zählt als erkannter Dart.

**Nicht dabei:** neue Spielregeln, Änderungen an der Erkennung, neues Aussehen.

## Ausgangslage

| Befund | Folge |
|---|---|
| `web` (Kalibrierung) und `live` (Spiel) sind getrennte Befehle | Startbefehl wählt den Schritt selbst |
| Klick auf die Scheibe ergänzt schon heute einen Dart (`live.js`, `POST /api/darts`), "Nächste Aufnahme" wertet ihn | Simulation braucht nur den Betrieb ohne Kameras |
| `/kalibrierung` kalibriert einzelne Kameras, der Link erscheint nur bei verrutschter Kamera | fester Knopf |
| `serve_live` und `choose_cameras` starten nacheinander Server auf demselben Port | Muster für alle Moduswechsel |

Vergleich mit der Referenz-App aus dem [501-Design](../2026-12-30-play-501/design.md) (statisch mit REA und aus dem APK: Klassen, Layouts, Texte; kein Java-Code gelesen):

| Thema | Referenz-App | Hier |
|---|---|---|
| Kalibrieren | Menüpunkt im Spielbildschirm (Kamera-Scoring eines Drittanbieters) | Knopf auf der Spielseite |
| Eingabe von Hand | Zahlentasten, keine klickbare Scheibe gefunden | Klick auf die Scheibe |
| Aufnahmeende | optional automatisch nach dem 3. Dart | nur "Nächste Aufnahme" |

## Ablauf

```mermaid
flowchart TD
    S["start"] -->|--simulate| SIM["Simulation"]
    S --> C{"3 Kameras?"}
    C -->|nein| N["Keine Kameras"]
    N -->|Erneut suchen| C
    N -->|Simulation starten| SIM
    C -->|ja| K{"Kalibrierung vollständig<br>und lesbar?"}
    K -->|nein| CAL["Erstkalibrierung"]
    CAL -->|Speichern| K
    K -->|ja| Z{"Kameras eindeutig<br>zugeordnet?"}
    Z -->|nein| A["Zuordnung von Hand"]
    Z -->|ja| L["Spielseite"]
    A --> L
    L <-->|"Kalibrierung / Speichern"| R["Neu kalibrieren"]
    L <-->|Schalter| SIM
    CAL -->|Schalter| SIM
```

## Oberfläche

```text
Spielseite          [Kalibrierung ▾]  cam1 | cam2 | cam3 | alle      [Simulation]
Simulation          Kennzeichnung "Simulation"                       [Kamerabetrieb]
Erstkalibrierung    heutige Seite                                    [Simulation]
Keine Kameras       Meldung des Fehlers      [Erneut suchen]  [Simulation starten]
```

Die Simulation blendet Kamerabilder, Kamerawarnungen, Erkennungsstatus, "Kalibrierung" und "Aufnahme bestätigen" aus. Alles andere (501, Korrektur, Rückgängig, Ansagen, Ergebnis) ist gleich.

## Key Decisions

### Neuer Befehl `start`

- **Decision:** `uv run finn-gewinnt start` mit `--port`, `--data`, `--turns`, `--simulate`. `web` und `live` bleiben.
- **Reason:** Ein Einstieg für den Alltag, die Einzelbefehle dienen weiter Fehlersuche und Tests (`web --replay`).
- **Trade-offs:** Drei Wege zum Start. Verworfen: Start ohne Unterbefehl, `web` und `live` ersetzen.

### Jeder Modus ist ein eigener Server

- **Decision:** `start` ist eine Schleife. Jeder Modus läuft als eigener Server auf demselben Port und endet mit dem nächsten Modus. `GET /api/mode` nennt den laufenden, die Seite wartet auf den Zielmodus und lädt neu (wie heute `openLive` in `assign.js`).
- **Reason:** Vorhandenes Muster. Kameras werden beim Wechsel sauber geschlossen und geöffnet.
- **Trade-offs:** Kurze Unterbrechung, andere offene Tabs müssen neu laden. Verworfen: ein Server mit nachträglich erzeugter Sitzung (mehr Umbau).

### Kalibrierung zuerst, wenn keine da ist

- **Decision:** Fehlt die Kalibrierung, ist sie unlesbar oder unvollständig, startet die Kalibrierung. Nach "Speichern" folgt die Spielseite.
- **Reason:** Kein Wissen über Befehlsreihenfolge nötig.
- **Trade-offs:** Eine beschädigte Datei führt zu neuen Klicks statt zu einer Fehlermeldung. Die Ursache steht im Terminal.

### Neu kalibrieren aus dem Spiel

- **Decision:** Fester Knopf "Kalibrierung": eine Kamera oder alle drei in einem Durchgang. Die eingebettete Kalibrierung nimmt dafür 1 oder 3 Kameras an. Ohne Speichern führt "Zurück" zur Spielseite.
- **Reason:** Nach Umhängen der Scheibe wären sonst drei Durchgänge nötig.
- **Trade-offs:** Vorher Darts ziehen. Noch nicht gewertete Darts wertet `LiveSession.recalibrate` beim Speichern. Das Spiel läuft weiter.

### Simulation auf drei Wegen

- **Decision:** `--simulate`, Angebot bei fehlenden Kameras, Schalter in der Oberfläche.
- **Reason:** Testen ohne Aufbau, auch aus dem laufenden Betrieb.
- **Trade-offs:** Mehr Zustände zu testen. Beim Wechsel gehen die Darts der offenen Aufnahme verloren. Den Schalter gibt es nur unter `start`.

### Simulation ist dieselbe Sitzung ohne Kameras

- **Decision:** `LiveSession` läuft ohne Bildquelle und Erkennung. Darts kommen nur über die vorhandenen Endpunkte, "Bestätigen" lehnt der Server ab.
- **Reason:** Getestet wird derselbe Code für Aufnahme, Spiel und Ansagen.
- **Trade-offs:** Erkennung und Ziehen der Darts werden nicht simuliert.

### Aufnahmeende in der Simulation

- **Decision:** "Nächste Aufnahme" entspricht dem Ziehen der Darts.
- **Reason:** Korrektur vor der Wertung bleibt testbar.
- **Trade-offs:** Ein Klick mehr je Aufnahme. Kein automatisches Ende nach dem 3. Dart.

### Eigene Ablage für die Simulation

- **Decision:** Spiele und Spieler unter `data/simulation/`.
- **Reason:** Testspiele laufen nie im Kamerabetrieb weiter und verfälschen keine Statistik.
- **Trade-offs:** Spieler sind in der Simulation neu anzulegen.

## Aufbau

```text
src/finn_gewinnt/
├── cli.py                 # Befehl start, Moduswahl (nutzt _live)
└── web/
    ├── server.py          # je Modus ein Server, Rückgabe: nächster Modus
    ├── mode_app.py        # neu: /api/mode, Wechsel (POST mit JSON-Body), Seite "Keine Kameras"
    ├── app.py             # 1 oder 3 Kameras, meldet das Speichern an start
    ├── session.py         # Betrieb ohne Bildquelle
    └── static/            # mode.js (neu), Knöpfe, Warten auf den Zielmodus, Simulation ausblenden
```

## Schnittstellen

| Stelle | Vertrag |
|---|---|
| `web/mode_app.py` | `Mode`: `calibration`, `assign`, `live`, `simulation`, `no_cameras` |
| `GET /api/mode` | `{"mode": "live", "switches": ["simulation"]}`, `switches` ohne `start` leer |
| `POST /api/mode` | `{"mode": "simulation" \| "camera"}`, beendet den Server |
| `web/static/mode.js` | zeigt die Schalter, wartet auf den Zielmodus, lädt neu |
| `web/server.py` | jeder Server liefert beim Ende den gewünschten nächsten Modus |
| `LiveSession` | `source=None` ist die Simulation, Zustand meldet `"simulated": true` |
| `web/app.py` | erlaubte Kamerazahlen (eingebettet 1 und 3) statt fest `required` |

## Tests

- Moduswahl mit Fake-Kameras: simulieren, keine Kameras, keine / kaputte / vollständige Kalibrierung
- Sitzung ohne Bildquelle: Darts, Wertung, Rückgängig, Bestätigen abgelehnt, eigene Ablage
- Browsertest: 501-Leg in der Simulation, Wechsel zwischen den Modi
- Von Hand am Aufbau: Erstkalibrierung bis Spielseite, "alle" neu kalibrieren, Schalter gibt die Kameras frei

## Verweise

- [Design der Erkennung](../2026-12-29-dart-detection/design.md)
- [501-Design](../2026-12-30-play-501/design.md)
- [Bedienung](../../../docs/bedienung.md): beim Umsetzen mit README auf `start` anpassen
