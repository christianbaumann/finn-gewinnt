---
datetime: 2026-12-30T18:21:26+01:00
author: Christian Baumann
tags: [darts, game, x01, 501, live-view, caller]
---

# 501 mit 1 bis 4 Spielern

## Ziel

`live` wird vom Trefferzähler zum Spiel: Die Kameras erkennen die Darts, die Software führt den Spielstand und sagt an.

**Dabei:**

- 1 bis 4 Spieler, 501, Double Out, Gewinn-Legs wählbar
- Spielstand, Checkout-Vorschlag, Statistik je Spiel, Revanche
- Ansagen aus eigenen Aufnahmen
- nach einem Neustart weiterspielen

**Nicht dabei:** Sätze, andere Startwerte, Double In, Masters/Straight Out, zweiter Bildschirm, Computergegner. Langzeitstatistik steht im [Backlog](../../../backlog.md).

**Ohne laufendes Spiel verhält sich `live` wie heute.** Das ersetzt "Nicht geplant: Spielregeln" aus dem [Design der Erkennung](../2026-12-29-dart-detection/design.md).

## Ausgangslage

| Befund | Folge |
|---|---|
| 96,8 % richtige Felder je Dart ([Messung](../../../docs/genauigkeit.md)), also grob jede 10. volle Aufnahme falsch | Korrigieren muss im Spiel schnell gehen |
| `LiveSession._finish_turn` verwirft die Aufnahme beim Ziehen | Dort übernimmt das Spiel sie |
| `Turn.following` behält eine leere Aufnahme | Im Spiel muss "Nächste Aufnahme" 0 zählen, sonst kommt nach drei Fehlwürfen niemand weiter |
| Fällt der erste Dart heraus, gilt die Scheibe als leer ([Backlog](../../../backlog.md)) | "Rückgängig" gibt dem Spieler die Aufnahme zurück |

Vorbild für Regeln und Ablauf ist eine verbreitete Dart-App (hier: Referenz-App, Android 3.1.2, nur statisch untersucht). Übernommen sind Regeln und Funktionen, kein Code, keine Texte, keine Sounds. Der Name der App erscheint nirgends im Projekt. Das Paket liegt lokal in `resources/referenz-app/` (nicht in Git).

## Ablauf

Eine Aufnahme vom Wurf bis zum nächsten Spieler:

```mermaid
stateDiagram-v2
    [*] --> Werfen
    Werfen --> Werfen: Dart erkannt oder korrigiert
    Werfen --> Gewertet: Darts gezogen oder "Nächste Aufnahme"
    Gewertet --> Werfen: nächster Spieler oder nächstes Leg
    Gewertet --> Ergebnis: letztes Gewinn-Leg
    Werfen --> Werfen: "Rückgängig" holt die vorige Aufnahme
    Ergebnis --> Werfen: "Rückgängig" oder "Revanche"
```

### Regeln

| Fall | Verhalten |
|---|---|
| Überworfen | Rest unter 0, Rest 1 oder Rest 0 ohne Double: Aufnahme zählt 0 und 3 Darts |
| Finish | Rest 0 mit Double oder Bull. Es zählen nur die Darts bis dahin |
| Weitere Darts nach Finish oder Überworfen | zählen nicht |
| Weniger als 3 Darts gezogen | fehlende zählen als Fehlwurf |
| Gezogen, aber kein Dart erkannt | Spieler bleibt dran. "Nächste Aufnahme" zählt 0 |
| Dart "unklar" | zählt 0 bis zur Korrektur, wie heute |
| Neues Leg | Anwurf wandert um einen Spieler |

Die Wertung gilt erst mit dem Ziehen. Bis dahin ändert eine Korrektur auch ein Finish oder Überworfen.

### Leg-Ende

- Wer zuerst auf 0 ist, gewinnt das Leg.
- Option **"bis alle fertig sind"**, nur bei 1 Leg und mindestens 3 Spielern: Fertige werden übersprungen, Schluss ist, wenn nur noch einer übrig ist.
- Allein endet das Leg mit dem eigenen Finish.

### Korrigieren und Rückgängig

- In der laufenden Aufnahme: Ändern, Ergänzen, Löschen, Abpraller und Bestätigen unverändert.
- "Rückgängig" öffnet die vorige Aufnahme mit ihren Darts. Wiederholbar, auch über Leg-Grenzen.
- Gesperrt, solange die laufende Aufnahme Darts enthält. Sonst gingen sie unbemerkt verloren.
- Danach geht es mit dem Ziehen neuer Darts oder "Nächste Aufnahme" weiter.
- Bestätigen (Speichern der Bilder) geht bei zurückgeholten Aufnahmen nicht, die Bilder sind nicht mehr im Speicher. War die Aufnahme bestätigt, setzt eine Änderung `verified` auf `false`, sonst verfälscht sie `evaluate`.

## Oberfläche

Der Spielstand steht über der heutigen Seite, aus Wurfentfernung lesbar (Beispielwerte):

```text
+--------------------------------------------------------------+
| Leg 2, Gewinn-Legs 3                 [Rückgängig] [Beenden]   |
|                                                              |
|  > ANNA   121      BEN   340      CARO   256      DAVID  501  |
|    Legs 1          Legs 0         Legs 0          Legs 0     |
|    Ø 58,2          Ø 41,0         Ø 47,1          Ø 0,0      |
|    zuletzt 85      zuletzt 41     zuletzt 60      -          |
|                                                              |
|  Checkout: T20 T11 D14             Rückstand/Vorsprung: +135  |
+--------------------------------------------------------------+
|  heutige Live-Seite: Scheibe, Trefferliste, Korrektur, Bilder |
+--------------------------------------------------------------+
```

- **Vor dem Spiel:** Spieler anlegen, auswählen, sortieren, entfernen. Gewinn-Legs und Option wählen, "Spiel starten".
- **Während des Wurfs:** Rest und Checkout-Vorschlag rechnen mit jedem Dart mit. Der Vorschlag passt zur Zahl der verbleibenden Darts.
- **Danach:** Ergebnis mit Statistik, "Revanche", "Neues Spiel", "Rückgängig".

### Statistik

| Wert | Berechnung |
|---|---|
| Average | Punkte / Darts x 3, je Leg und je Spiel |
| Höchste Aufnahme, 100+, 140+, 180 | gewertete Aufnahmen, Überworfen zählt 0 |
| Höchstes Finish | Rest vor der Aufnahme mit dem Finish |
| Doppelquote | Finishes / Darts, die bei Rest 50 oder geradem Rest bis 40 geworfen wurden |
| Rangliste | gewonnene Legs, bei Gleichstand kleinerer Rest im letzten Leg. Bei "bis alle fertig sind" die Reihenfolge der Finishes |

Die Referenz-App fragt die Darts auf Double ab. Hier kennt die Erkennung jeden Dart, die Frage entfällt.

## Ansagen

| Moment | Ansage |
|---|---|
| Spiel startet | "Game On" |
| 3. Dart, nicht überworfen, kein Finish | Punkte der Aufnahme, nach einer Korrektur erneut |
| Überworfen | sofort "0" |
| Finish | sofort "Game Shot", beim letzten Leg "Game Shot and the Match" |
| 2 s nach dem Wechsel | "Du brauchst" + Rest, nur wenn er mit 3 Darts zu beenden ist |
| Weniger als 3 Darts gezogen | keine Punkte |

**Aufnahmen:** 172 Zahlen und 4 Wörter.

- Zahlen 0 bis 180 ohne 163, 166, 169, 172, 173, 175, 176, 178, 179 (mit 3 Darts nicht möglich). Dieselben Dateien dienen für den Rest.
- Nicht zu beenden sind neben Resten über 170: 159, 162, 163, 165, 166, 168, 169. Alle ansagbaren Reste sind damit aufgenommen.

Von der Aufnahme zur Datei:

```text
data/ansagen/*.m4a             lange Aufnahmen, feste Reihenfolge, etwa 1 s Pause (nicht in Git)
      |  tools/cut_calls.py    schneidet mit ffmpeg an den Pausen, benennt nach der Reihenfolge
      v                        Zahl der Stücke stimmt nicht: Abbruch mit Hinweis
src/finn_gewinnt/web/static/ansagen/
      0.mp3 ... 180.mp3, game-on.mp3, game-shot.mp3, match.mp3, du-brauchst.mp3   (in Git)
```

Fehlt eine Datei, bleibt es an der Stelle still. `ffmpeg` braucht nur, wer Aufnahmen schneidet. Der Browser spielt Ton erst nach einem Klick auf der Seite, das erledigt "Spiel starten". Nach einem Neuladen ist wieder ein Klick nötig.

> **Vor dem ersten Commit der Aufnahmen prüfen:** Das GitHub-Repo ist öffentlich, die Stimme bleibt dauerhaft in der Historie. Spielernamen werden deshalb nicht aufgenommen.

## Aufbau

Neue und geänderte Dateien:

```text
src/finn_gewinnt/
├── domain/
│   ├── game.py          # neu: Spieler, Aufnahmen -> Spielstand
│   ├── checkout.py      # neu: Vorschlag aus Rest und verbleibenden Darts
│   ├── statistics.py    # neu: Werte und Rangliste am Spielende
│   └── turn.py          # unverändert
├── game_storage.py      # neu: Spieler und Spiele als JSON
└── web/
    ├── calls.py         # neu: Änderung am Spielstand -> Ansagen
    ├── session.py       # gibt beendete Aufnahmen ans Spiel, "Rückgängig"
    ├── live_app.py      # neue Endpunkte
    └── static/
        ├── live.html, live.js   # meldet jeden neuen Stand als Ereignis "state"
        ├── game.js              # neu: Spielstart und Spielstand
        ├── players.js           # neu: gespeicherte Spieler
        ├── result.js            # neu: Ergebnis, Revanche
        ├── calls.js             # neu: spielt Ansagen ab
        └── ansagen/             # neu: MP3-Dateien
tools/cut_calls.py       # neu
docs/ansagen.md          # neu: Sprechliste und Anleitung
```

`live.js` fragt weiter als Einziges `/api/state` ab und löst je Antwort `document.dispatchEvent(new CustomEvent("state", { detail: state }))` aus. Die neuen Skripte hören nur darauf. So bleiben sie voneinander unabhängig.

### Datenfluss

```mermaid
flowchart LR
    Scene -->|NewDart| S[LiveSession]
    Scene -->|DartsPulled| S
    UI[Browser] -->|Korrektur, Rückgängig| S
    S -->|laufende und beendete Aufnahmen| G[domain/game.py]
    G -->|Spielstand| S
    S -->|nach jeder Aufnahme| F[(data/games/)]
    S -->|/api/state mit game und calls| UI
```

### Kern

`Game` ist unveränderlich wie `Turn` und kennt weder Kamera noch Web:

```python
@dataclass(frozen=True)
class Game:
    players: tuple[str, ...]          # in Startreihenfolge
    legs_to_win: int
    play_on: bool                     # bis alle fertig sind
    turns: tuple[tuple[Dart, ...], ...] = ()

    def finish_turn(self, darts) -> "Game": ...
    def undo(self) -> tuple["Game", tuple[Dart, ...]]: ...
    def standing(self, current=()) -> Standing: ...   # rechnet alle Aufnahmen durch
```

`standing` bestimmt Leg, Reihenfolge, Rest und Sieger jedes Mal aus `turns`. Mit den Darts der laufenden Aufnahme liefert es die Vorschau.

### Schnittstelle

| Endpunkt | Zweck |
|---|---|
| `GET /api/state` | zusätzlich `game` (ohne Spiel `null`) und `calls` |
| `GET`, `POST /api/players`, `DELETE /api/players/{name}` | Spieler |
| `POST /api/game` | Spiel starten, auch Revanche |
| `POST /api/game/undo` | vorige Aufnahme zurückholen |
| `DELETE /api/game` | Spiel beenden |

- `calls` trägt fortlaufende Nummern. Der Browser spielt nur neue und beim Laden keine alten.
- Eine zurückgeholte Aufnahme bekommt eine neue Nummer. Verspätete Klicks weist `LiveSession._check` damit wie heute ab.

### Speicher

- `data/players.json`: Namen. Entfernen löscht keine gespeicherten Spiele.
- `data/games/<Zeit>.json`: Einstellungen, Spieler, alle Aufnahmen mit Feld, Position und Sicherheit, dazu `läuft`, `fertig` oder `abgebrochen`.
- Geschrieben nach jeder Aufnahme und nach "Rückgängig". `live` setzt beim Start das laufende Spiel fort. Nur die Darts der offenen Aufnahme gehen verloren.

## Prüfung

| Ebene | Was |
|---|---|
| Unit | Regeln je Tabellenzeile, Anwurf, "bis alle fertig sind", Rückgängig über Leg-Grenzen, Statistik, Vorschläge für alle Reste von 2 bis 170, Ansagen |
| Integration | `LiveSession` mit `ReplaySource`: Ziehen wechselt den Spieler, Neustart setzt fort, ohne Spiel bleibt alles gleich |
| Browser | ein kurzes Spiel zu zweit samt Korrektur und Rückgängig |
| Von Hand | ein Leg zu viert an der echten Scheibe, Lesbarkeit aus Wurfentfernung, Verständlichkeit der Ansagen |

## Key Decisions

### Ziehen der Darts wertet die Aufnahme

- **Decision:** Mit dem Ziehen zählt die Aufnahme, der Nächste ist dran. "knapp" und "unklar" werden nur markiert.
- **Reason:** Kein Gang zum Rechner nach jeder Aufnahme. So arbeitet auch die Kamera-Anbindung der Referenz-App.
- **Trade-offs:** Fehler fallen womöglich erst später auf. Verworfen: jede Aufnahme bestätigen, bei Unsicherheit anhalten.

### Rückgängig statt freier Änderung alter Aufnahmen

- **Decision:** Nur die laufende Aufnahme ist änderbar, "Rückgängig" geht Aufnahme für Aufnahme zurück.
- **Reason:** Verhalten der Referenz-App. Eine alte Aufnahme zu ändern könnte ein Leg nachträglich beenden und alle folgenden Würfe den falschen Spielern zuordnen.
- **Trade-offs:** Wer drei Aufnahmen zurückgeht, gibt die späteren neu ein. Anders als im Vorbild bleiben die Darts der zurückgeholten Aufnahme erhalten.

### Spielstand aus den Aufnahmen berechnen

- **Decision:** Gespeichert werden nur Einstellungen und Aufnahmen, alles andere wird berechnet.
- **Reason:** Korrektur, Rückgängig und Neustart brauchen keine eigene Logik.
- **Trade-offs:** Rechnet bei jeder Abfrage alle Aufnahmen durch, bei wenigen Hundert unkritisch. Verworfen: mitgeführter Spielstand.

### Kleiner Umfang

- **Decision:** 501, Double Out, Gewinn-Legs, 1 bis 4 Spieler.
- **Reason:** Der gewünschte erste Schritt, vollständig spielbar.
- **Trade-offs:** Weitere X01-Einstellungen der Referenz-App fehlen vorerst.

### Spielstand auf der Live-Seite

- **Decision:** Eine Seite, Spielstand oben, Korrektur darunter.
- **Reason:** Korrigieren bleibt ohne Seitenwechsel erreichbar.
- **Trade-offs:** Weniger Platz als auf einer eigenen Seite. Verworfen: getrennte Spielseite, zweiter Bildschirm.

### Eigene Ansagen im Repo

- **Decision:** Eigene Aufnahmen, von einem Skript geschnitten, die fertigen Dateien in Git.
- **Reason:** Keine fremden Sounds, nach jedem Klon sofort dabei.
- **Trade-offs:** Die Stimme ist öffentlich. Verworfen: `data/ansagen/` für die fertigen Dateien, eigenes privates Repo.

### Ansagen in Python bestimmen

- **Decision:** Der Server legt fest, was wann angesagt wird, der Browser spielt nur ab.
- **Reason:** Ohne Browser testbar.
- **Trade-offs:** Sind zwei Fenster offen, sprechen beide.

### JSON-Dateien statt Datenbank

- **Decision:** Eine Datei je Spiel unter `data/`.
- **Reason:** Wie Kalibrierung und Aufnahmen, keine neue Abhängigkeit.
- **Trade-offs:** Langzeitstatistik muss später alle Dateien lesen.

### Nachtrag: künstliche Stimme

- **Decision:** Die Ansagen spricht Kokoro-82M `bm_george` (männlich, britisch, Apache-2.0) über `tools/speak_calls.py`, nicht der Nutzer. Ersetzt "Eigene Ansagen im Repo" bei der Herkunft der Aufnahmen. Die vierte Wortansage heißt "You require" (Datei weiter `du-brauchst.mp3`).
- **Reason:** Wunsch des Nutzers (2026-12-30).
- **Trade-offs:** Die eigene Stimme wird nicht öffentlich. Die Variante `af_nicole` steht im Backlog.
