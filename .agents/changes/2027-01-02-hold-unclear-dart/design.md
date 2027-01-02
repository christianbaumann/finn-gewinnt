---
datetime: 2027-01-02T11:01:08+01:00
author: Christian Baumann
tags: [darts, live, erkennung, ansagen]
---

# Bei unklarem Dart nicht zum Nächsten wechseln

## Ziel

Steht in der Spalte "Sicherheit" "unklar", wechselt der Spieler erst, wenn der Nutzer den Dart geprüft oder korrigiert hat. Bildschirm und Ansage melden das.

**Nicht dabei:** übersehene Darts (`Unrecognized`, keine Zeile und damit kein "unklar"), "knapp", Änderungen an der Erkennung.

## Ausgangslage

| Thema | Heute |
|---|---|
| Wechsel | mit dem Ziehen der Darts (`DartsPulled`) oder "Nächste Aufnahme", nicht nach dem 3. Dart (`LiveSession._finish_turn` in [session.py](../../../src/finn_gewinnt/web/session.py)) |
| "unklar" | Position nicht bestimmbar (`Confidence.UNCLEAR`), der Dart zählt 0 ([turn.py](../../../src/finn_gewinnt/domain/turn.py)) |
| Auflösen | Klick auf die Scheibe, "Abpraller (0)" oder Mülleimer |

## Ablauf

**Gesperrt** ist die Aufnahme, solange ein zählender Dart "unklar" ist.

```mermaid
flowchart TD
    D[Dart unklar] --> M[Balken und Ansage]
    M --> Q{Was kommt zuerst?}
    Q -->|Korrektur| K[Sperre weg]
    K --> Z[Ziehen wechselt wie heute]
    Q -->|Darts gezogen| H[Aufnahme bleibt offen<br>Ansage wiederholen<br>neue Würfe ignorieren]
    H -->|letzter unklarer Dart geklärt| W[werten und wechseln]
```

| Aktion während der Sperre | Verhalten |
|---|---|
| "Nächste Aufnahme" | gesperrt, `POST /api/next` antwortet 409 |
| "Beenden", neues Spiel | möglich, verwirft die Sperre |
| Neukalibrieren | möglich, Aufnahme bleibt offen und gilt als gezogen |
| "Rückgängig" | wie heute gesperrt, solange die Aufnahme neue Darts enthält |

## Meldungen

| Wann | Balken (rot) |
|---|---|
| unklar, Darts stecken | "Dart 2 ist unklar: richtige Stelle anklicken, Abpraller oder löschen." |
| unklar, Darts gezogen | zusätzlich "Noch nicht werfen." |

Ansage "Please check your dart" beim Erkennen und nochmal beim Ziehen. Ist der Dart geklärt, läuft eine noch wartende Ansage nicht mehr.

## Umsetzung

**Reihenfolge:** nach dem Merge von `2027-01-02-cricket-clock`. [Task 01](../2027-01-02-cricket-clock/tasks/01-prepare-game-types.md) baut `session.py`, `calls.py` und `game.js` um.

| Stelle | Änderung |
|---|---|
| `web/session.py` | Sperre, Merker "gezogen", `/api/state` meldet die unklaren Darts. `domain/` bleibt unverändert |
| `web/live_app.py` | 409 für `/api/next` |
| `web/calls.py` | neue Ansage, Summe zurückhalten |
| `web/static/` | Balken, Knopf gesperrt, neue MP3 |
| `tools/cut_calls.py` | Eintrag `check-dart` in `CALLS`, gesprochen mit `tools/speak_calls.py` ([Anleitung](../../../docs/ansagen.md)) |
| `docs/bedienung.md`, `docs/ansagen.md` | Sperre, neue Ansage |

### Schnittstelle der Sperre

| Wo | Inhalt |
|---|---|
| `LiveSession` | Eigenschaft "gesperrt" (ein zählender Dart ist unklar), Merker "gezogen" |
| `/api/state` | `unclear`: Indizes (ab 0, wie `/api/darts/{index}`) der sperrenden Darts; `pulled`: Darts sind gezogen |

Fallen:

- `announce()` liefert beim Wechsel nur den Rest des Nächsten. Klärt eine Korrektur die gezogene Aufnahme, müssen Summe (oder "Game Shot") **und** Rest kommen.
- `_save` schreibt die aktuelle Kalibrierung. Nach Neukalibrieren darf die offene Aufnahme nicht mit alten Bildern und neuer Kalibrierung überschrieben werden: vorher speichern, danach wie bei `_Record.lost` behandeln.
- `add` ruft `Scene.occupy()` auf. Nach dem Ziehen darf ein von Hand ergänzter Dart die leere Scheibe nicht als belegt markieren.

Tests ohne Kameras: `tests/test_session.py` (`ReplaySource`), `tests/test_calls.py`, `tests/test_browser.py`.

## Key Decisions

### Wechsel automatisch nach der Korrektur

- **Decision:** Sind die Darts schon gezogen, wertet und wechselt die Korrektur des letzten unklaren Darts.
- **Reason:** Kein Extraklick.
- **Trade-offs:** "Nächste Aufnahme" als Bestätigung verworfen. Eine falsche Korrektur oder ein zusätzlich übersehener Dart braucht "Rückgängig".

### Würfe während der Sperre ignorieren

- **Decision:** Nach dem Ziehen zählt kein neu erkannter Dart, bis die Sperre weg ist.
- **Reason:** Sonst landen die Würfe des Nächsten in der offenen Aufnahme.
- **Trade-offs:** Wer trotzdem wirft, ergänzt die Darts von Hand. Puffern verworfen: viel Aufwand für einen Regelverstoß.

### Ansage zweimal, Balken statt nur roter Zeile

- **Decision:** Englisch mit `bm_george`, beim Erkennen und beim Ziehen. Dazu ein roter Balken.
- **Reason:** Die rote Zeile wird übersehen, ein Hinweis erst beim Ziehen kommt spät.
- **Trade-offs:** Eine Ansage mehr pro Fall.

### Summen-Ansage erst nach der Klärung

- **Decision:** Keine Summe und kein "No score!", solange gesperrt.
- **Reason:** Die Summe zählt den unklaren Dart als 0.
- **Trade-offs:** Die Summe kommt später.

### Löschen klärt

- **Decision:** Das Löschen des unklaren Darts hebt die Sperre auf und wechselt gegebenenfalls.
- **Reason:** Kein Extraklick bei einem Fehlalarm.
- **Trade-offs:** Wer löschen und neu setzen will, korrigiert besser per Klick auf die Scheibe.

### Neukalibrieren wertet nicht

- **Decision:** Die gesperrte Aufnahme bleibt offen.
- **Reason:** Heute würde sie gewertet, also Wechsel mit ungeprüftem Dart.
- **Trade-offs:** Sonderfall beim Speichern (siehe Fallen).

### Nur zählende Darts sperren

- **Decision:** Ein unklarer Dart nach Überworfen oder Finish sperrt nicht. "knapp" sperrt nie.
- **Reason:** Ohne Wirkung auf den Stand bzw. zu häufig.
- **Trade-offs:** Ein falsch gelesener "knapp"-Dart geht wie heute durch.

### Auch ohne laufendes Spiel

- **Decision:** Gleiche Sperre, Balken und Ansage.
- **Reason:** Ein Verhalten, und die Korrektur geht beim Ziehen nicht verloren.
- **Trade-offs:** Freies Werfen hält bei "unklar" ebenfalls an. In der Simulation gibt es kein "unklar".
