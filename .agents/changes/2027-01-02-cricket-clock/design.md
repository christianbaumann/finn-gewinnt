---
datetime: 2027-01-02T10:44:55+01:00
author: Christian Baumann
tags: [darts, game, cricket, around-the-clock, statistics, caller]
---

# Cricket, Around the Clock und Verlauf je Spieler

## Ziel

Zwei neue Spielarten mit demselben Umfang wie [501](../2026-12-30-play-501/design.md): 1 bis 4 Spieler, Gewinn-Legs, Rückgängig, Fortsetzen nach Neustart, Ergebnis mit Statistik, Revanche, Ansagen. Dazu ein Verlauf je Spieler für alle drei Spielarten.

**Nicht dabei:** Sets, Best of, Unentschieden, "bis alle fertig sind" für die neuen Spiele, Solo-Trainings (Cricket auf wenige Darts, Cricket Scoring, Round the World Scoring).

Vorbild für Regeln und Vorgaben ist dieselbe Dart-App wie bei 501 (hier: Referenz-App). Ihre Regeln sind aus dem mit JADX dekompilierten Code gelesen, nicht durch Ausführen geprüft. Übernommen sind Regeln und Funktionen, kein Code, keine Texte, keine Sounds. Der Name der App erscheint nirgends im Projekt.

**Lieferung:** ein Design, ein PR.

## Ausgangslage

| Baustein | Heute | Änderung |
|---|---|---|
| Erkennung | liefert Feld und Position je Dart | keine |
| Rückgängig, Neustart | Stand wird aus den Aufnahmen berechnet | Prinzip bleibt |
| `domain/game.py`, `statistics.py`, `checkout.py` | nur 501 | gemeinsame Basis abtrennen |
| `game_storage.py` | Datei ohne Spielart | Feld `type` |
| `web/session.py`, `web/calls.py` | Rest, Checkout, Überworfen | je Spielart |
| `static/game.js`, `result.js`, `live.html` | "501 spielen" | Spielart wählen, eigene Anzeige |
| `domain/board.py` | inneres und äußeres Single gleich | unterscheiden |

## Cricket

### Einstellungen

| Einstellung | Auswahl (Vorgabe zuerst) |
|---|---|
| Spiel | Cricket, Tac Tics, Random Cricket |
| Wertung | Standard, Cut Throat, No Score |
| Gewinn-Legs | 1 |

| Spiel | Ziele |
|---|---|
| Cricket | 20 bis 15, Bull |
| Tac Tics | 20 bis 10, Bull |
| Random Cricket | 7 zufällige aus 1 bis 20 und Bull (Bull nicht sicher dabei), absteigend, Bull zuletzt. Gezogen bei Spielstart und Revanche, sichtbar, für alle Spieler und Legs gleich |

### Regeln

| Fall | Verhalten |
|---|---|
| Marks | Single 1, Double 2, Triple 3, "25" 1, "BULL" 2 |
| Ziel zu | 3 Marks beim Spieler. Tot: bei allen zu |
| Standard | Überzählige Marks geben dem Werfer Punkte (Zahl, Bull 25), solange ein Gegner das Ziel offen hat |
| Cut Throat | Diese Punkte gehen an alle, die das Ziel offen haben |
| No Score | Keine Punkte |
| Ein Dart mit Überlauf | T20 bei 2 Marks: 1 Mark schließt, 2 zählen als Punkte |
| Totes Ziel, kein Ziel | zählt nicht |
| Sieg | Alle Ziele zu, dazu Standard: Punkte mindestens so hoch wie bei jedem; Cut Throat: höchstens so hoch; No Score: nichts weiter |
| Mehrere erfüllen den Sieg | der Erste in der Startreihenfolge |
| Zeitpunkt | Gewertet mit dem Ziehen, geprüft für alle Spieler, nicht nur den Werfer. Spätere Darts der Aufnahme zählen noch |

## Around the Clock

### Einstellungen

| Einstellung | Auswahl (Vorgabe zuerst) |
|---|---|
| Feld | Double, Single, nur inneres Single, nur äußeres Single, Triple |
| Modus | bis getroffen; 1 Dart; 3 Darts; 3 Darts bis 1, 2 oder 3 Treffer |
| Reihenfolge | 1 bis 20, 20 bis 1, im Uhrzeigersinn, gegen den Uhrzeigersinn, Zufall |
| Zufall (nur bei "Zufall") | laufend neu ziehen, einmal je Spiel mischen |
| Bull | mit, ohne. Bei Triple nie |
| Gewinn-Legs | 1 |

| Reihenfolge | Folge |
|---|---|
| 1 bis 20 | Bull zuletzt |
| 20 bis 1 | Bull **zuerst** |
| im Uhrzeigersinn | 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5, 20, Bull |
| gegen den Uhrzeigersinn | 5, 12, 9, 14, 11, 8, 16, 7, 19, 3, 17, 2, 15, 10, 6, 13, 4, 18, 1, 20, Bull |

### Was trifft

- Nur das aktuelle Ziel, Double und Triple überspringen nichts.
- Single: beide Single-Flächen. Double oder Triple der Zahl zählen nicht.
- Bull: bei allen Single-Varianten nur "25", bei Double nur "BULL".

### Wann das Ziel weiterrückt

| Modus | Rückt weiter | Leg-Sieg |
|---|---|---|
| bis getroffen | bei Treffer sofort, der nächste Dart gilt dem nächsten Ziel | wer zuerst alle hat |
| 1 Dart | nach jedem Dart | meiste Treffer |
| 3 Darts | nach jeder Aufnahme | meiste Treffer |
| 3 Darts bis 1, 2, 3 Treffer | nach jeder Aufnahme. Geschafft: Ziel erledigt. Nicht geschafft: es kommt nach allen anderen offenen wieder. Treffer sammeln sich nicht | wer zuerst alle hat |

- "Wer zuerst alle hat" beendet das Leg sofort, spätere Darts zählen nicht.
- "Meiste Treffer": alle spielen alle Ziele. Bei Gleichstand **Stechen**: Die Gleichen werfen am Brett, der Sieger wird von Hand gewählt.
- Weniger als 3 Darts gezogen: fehlende zählen als Fehlwurf, wie bei 501.
- Die Vorschau der nächsten 3 Ziele erscheint nicht bei "laufend neu ziehen".

## Abweichungen von der Referenz-App

| Dort | Hier |
|---|---|
| Modus "1 Dart": gewinnt, wer zuerst alle Ziele beworfen hat, also immer der Startspieler | meiste Treffer, Stechen |
| MPR, beste Aufnahme und Rang nur aus dem ersten Leg | über alle Legs |
| MPR zählt je nach Ansicht wirkungslose Marks | nur Marks, die schließen oder punkten |
| Beliebig viele Spieler, Tac Tics nur zu zweit | 1 bis 4 für alle |
| Sets, Best of, Unentschieden | nur Gewinn-Legs |
| Marks und Treffer von Hand | Kameras, Korrektur wie bei 501 |

## Oberfläche

Vor dem Spiel wählt man die Spielart, danach erscheinen ihre Einstellungen. Der Spielstand steht wie bei 501 über der Live-Seite (Beispielwerte):

```text
Cricket, Standard                Around the Clock, Double

        ANNA    > BEN                      > ANNA     BEN
  20     (X)       /               Ziel        D7       D4
  19      X       (X)              danach   D8 D9 D10
  18                               offen       15       18
  ...                              Treffer   5/14     3/12
  Bull    /        X               Legs         0        1
  Punkte 38        0
  MPR   2,4      1,9
  Legs    1        0               / 1 Mark, X 2 Marks, (X) zu
```

Nach dem Spiel: Rangliste, Statistik, "Revanche" (gleiche Einstellungen, Zufall neu), "Neues Spiel", "Rückgängig".

| Spielart | Statistik je Spiel | Rangliste nach den Legs |
|---|---|---|
| 501 | unverändert | unverändert |
| Cricket | MPR, beste Aufnahme in Marks, Punkte | Punkte (Cut Throat: wenigste), dann Marks |
| Around the Clock | Darts, Trefferquote gesamt und je Ziel | wenigste offene Ziele, dann Treffer |

## Verlauf je Spieler

Eigener aufklappbarer Bereich auf der Live-Seite. Spieler wählen, dann je Spielart:

| Spielart | Werte |
|---|---|
| alle | Spiele, Siege, Siegquote, die letzten 30 Spiele mit Datum und Sieger, einzeln löschbar |
| 501 | Average, höchstes Finish, Doppelquote |
| Cricket | MPR gesamt und je Wertung |
| Around the Clock | Trefferquote je Feld und Ziel, beste und mittlere Darts je Modus |

- Quelle sind die Dateien unter `data/games/`, auch schon gespeicherte 501-Spiele. Simulationsspiele bleiben getrennt.
- Nur beendete Spiele zählen. Alle Werte rechnen über alle Spiele, die Liste zeigt 30.
- Siege und Siegquote nur aus Spielen ab 2 Spielern.
- Löschen entfernt das ganze Spiel, also für alle Mitspieler.
- Damit entfällt "Langzeitstatistik je Spieler" im [Backlog](../../../backlog.md).

## Ansagen

Vorhandene bleiben: "Game On", "Game Shot", "Game Shot and the Match", Kameras. Neu:

| Spielart | Moment | Ansage |
|---|---|---|
| Cricket | nach dem 3. Dart, ohne Sieg | "No marks", "One mark" bis "Nine marks" |
| Around the Clock | 2 s nach dem Wechsel | "You require" + Ziel |

- "Game Shot" kommt, sobald die laufende Aufnahme einen Sieger ergibt. "Meiste Treffer": mit dem Ziehen oder der Wahl beim Stechen.
- Das Ziel setzt sich aus Dateien zusammen: `du-brauchst`, dazu `double`, `triple`, `inner` oder `outer`, dann die vorhandene Zahl oder `bull`.
- Neue Dateien: `no-marks`, `marks-1` bis `marks-9`, `double`, `triple`, `inner`, `outer`, `bull`. Eintragen in `CALLS` (`tools/cut_calls.py`), sprechen mit `tools/speak_calls.py` ([Anleitung](../../../docs/ansagen.md)).

## Aufbau

```text
src/finn_gewinnt/
├── domain/
│   ├── match.py             # neu, aus game.py: Spieler, Legs, Aufnahmen, Rückgängig, Fehler
│   ├── x01.py               # bisher game.py
│   ├── cricket.py           # neu
│   ├── around_the_clock.py  # neu
│   ├── statistics.py        # Werte je Spiel, je Spielart
│   ├── history.py           # neu: Werte je Spieler über viele Spiele
│   └── board.py             # inneres/äußeres Single unterscheiden
├── game_storage.py          # "type", Einstellungen je Spielart, Spiele auflisten und löschen
└── web/                     # Zustand, Ansagen, Anzeige, Ergebnis je Spielart
```

Jede Spielart ist ein unveränderliches Objekt mit der Schnittstelle von heute:

```python
finish_turn(darts) -> Spiel
undo() -> tuple[Spiel, darts]
standing(current=()) -> Stand   # rechnet alle Aufnahmen durch
```

```mermaid
flowchart LR
    Scene -->|Darts| S[LiveSession]
    UI[Browser] -->|Spielart, Korrektur, Rückgängig, Stechen| S
    S --> M[match.py]
    M --- X[x01] & C[cricket] & A[around_the_clock]
    S --> F[(data/games/)]
    F --> H[history.py]
    H --> UI
    S -->|/api/state mit type| UI
```

### Erweiterungspunkte

Damit die Spielarten parallel entstehen können, bringt jede fast nur eigene Dateien mit:

```text
domain/match.py                Spieler, Legs, Aufnahmen, Rückgängig
domain/games.py                Verzeichnis: type -> Klasse          (1 Zeile je Spiel)
domain/<spiel>.py              Regeln und Statistik je Spiel
web/games/<spiel>.py           state(), announce(), result()
web/static/games/<spiel>.js    Einstellungen, Spielstand, Ergebnis  (1 Script-Zeile in live.html)
web/history_app.py             Endpunkte des Verlaufs
tests/test_<spiel>*.py         eigene Testdateien, auch für Browser und Session
```

Zur Schnittstelle oben kommen:

```python
options() -> dict                               # alles außer Spielern, Legs, Aufnahmen
from_options(players, legs_to_win, options)     # aus Speicher und API
```

In der API stehen sie unter `options`, in der Spieldatei flach wie heute.

### Schnittstelle

| Endpunkt | Änderung |
|---|---|
| `POST /api/game` | zusätzlich `type` und dessen Einstellungen |
| `GET /api/state` | `game.type`, Felder je Spielart |
| `POST /api/game/tiebreak` | neu: Sieger des Stechens |
| `GET /api/history?player=` | neu: Werte und letzte Spiele |
| `DELETE /api/history/{spiel}` | neu: Spiel löschen, nicht das laufende |

### Speicher

- `data/games/<Zeit>.json`: neues Feld `type`. Fehlt es, ist es 501, alte Dateien bleiben lesbar.
- Zufall: gespeichert werden die Ziele (Random Cricket) oder ein Startwert (Around the Clock). So liefern Neustart und Rückgängig dieselbe Folge.
- Die Wahl beim Stechen steht je Leg in der Datei. "Rückgängig" nimmt zuerst sie zurück.

## Prüfung

| Ebene | Was |
|---|---|
| Unit | je Regelzeile, alle Modi, Felder und Reihenfolgen, Zufall reproduzierbar, Stechen, Rückgängig über Leg-Grenzen, Statistik, Verlauf, Ansagen |
| Bestand | 501-Tests bleiben nach dem Umbau grün, alte Spieldateien laden |
| Integration | `LiveSession` mit `ReplaySource`: je neuer Spielart Wechsel, Neustart, Stechen |
| Browser | je neuer Spielart ein kurzes Spiel zu zweit, Verlauf mit Löschen |
| Von Hand | je ein Leg an der echten Scheibe, inneres/äußeres Single, Verständlichkeit der Ansagen |

## Key Decisions

### Voller Umfang wie 501

- **Decision:** Beide Spiele mit allen Mehrspieler-Varianten der Referenz-App, einschließlich Ansagen und Statistik, in einem Schritt.
- **Reason:** Wunsch des Nutzers.
- **Trade-offs:** Großer PR. Verworfen: nur spielbar ohne Statistik und Ansagen; Around the Clock zuerst allein; Solo-Trainings.

### Eigene Klasse je Spielart

- **Decision:** Gemeinsame Basis `match.py`, je Spielart ein Modul.
- **Reason:** Regeln und Stand unterscheiden sich stark, Spieler, Legs und Rückgängig nicht.
- **Trade-offs:** 501 wird umgebaut.

### Spielstand weiter aus den Aufnahmen

- **Decision:** Gespeichert werden Einstellungen und Eingaben (Aufnahmen, Zufall, Stechen).
- **Reason:** Wie bei 501: Korrektur, Rückgängig und Neustart brauchen keine eigene Logik.
- **Trade-offs:** "Laufend neu ziehen" muss aus dem Startwert wiederholbar sein. Nach "Rückgängig" kommt dasselbe Ziel.

### Vorgaben der Referenz-App

- **Decision:** Alles wählbar, vorbelegt wie dort, auch Feld **Double** und Zufall **laufend neu**.
- **Reason:** Wunsch des Nutzers.
- **Trade-offs:** Verbreitet ist Around the Clock auf Single, dafür muss man umstellen.

### Fehler nicht nachbauen

- **Decision:** Offensichtliche Fehler der App werden richtig gerechnet (siehe Abweichungen).
- **Reason:** Nachbauen hätte keinen Nutzen.
- **Trade-offs:** Werte können von der App abweichen. Beim Modus "1 Dart" ist "meiste Treffer" unsere Festlegung, die App gibt dafür kein Vorbild.

### Nur Gewinn-Legs, 1 bis 4 Spieler

- **Decision:** Match wie bei 501. Allein ist es Training.
- **Reason:** Einheitlich mit dem Bestand.
- **Trade-offs:** Keine Sets, kein Best of, keine größeren Runden.

### Stechen am Brett

- **Decision:** Die Software fragt nur nach dem Sieger.
- **Reason:** Seltener Fall.
- **Trade-offs:** Nicht automatisch erkannt.

### Neue Ansagen

- **Decision:** Marks bei Cricket, Ziel bei Around the Clock.
- **Reason:** Wunsch des Nutzers, die App sagt hier nichts.
- **Trade-offs:** Zusammengesetzte Ansagen klingen weniger flüssig. Verworfen: jeder einzelne Dart.

### Verlauf für alle drei Spiele

- **Decision:** Auch 501.
- **Reason:** Die Spiele sind schon gespeichert, ohne 501 wäre die Statistik lückenhaft.
- **Trade-offs:** Liest bei jedem Aufruf alle Spieldateien. Verworfen: 501 im Backlog lassen.
