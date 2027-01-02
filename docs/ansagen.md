# Ansagen

`tools/cut_calls.py` schneidet lange Sprachaufnahmen an den Pausen zu den Dateien in `src/finn_gewinnt/web/static/ansagen/`. Dafür ist `ffmpeg` nötig (`brew install ffmpeg`, Windows: `winget install ffmpeg`), zum Spielen nicht.

## Mitgeliefert

Die 197 MP3-Dateien liegen im Repo, nach einem Klon ist nichts zu installieren. Gesprochen sind sie mit [Kokoro-82M](#mit-künstlicher-stimme), Stimme `bm_george` (Apache-2.0). `live` spielt, was in `src/finn_gewinnt/web/static/ansagen/` liegt, fehlende Dateien bleiben still.

Andere Stimme: [künstlich erzeugen](#mit-künstlicher-stimme) oder [selbst aufnehmen](#aufnehmen), dann [schneiden](#schneiden). Das Schneiden überschreibt die mitgelieferten Dateien.

## Sprechliste

Feste Reihenfolge, 197 Ansagen:

1. "No score!" für 0 Punkte (Datei `no_score.mp3`), dann die Zahlen 1 bis 180 aufsteigend, ohne 163, 166, 169, 172, 173, 175, 176, 178, 179 (mit 3 Darts nicht möglich)
2. "Game On"
3. "Game Shot"
4. "Game Shot and the Match"
5. "You require" (Datei `du-brauchst.mp3`)
6. "Camera one is black", "Camera two is black", "Camera three is black" (Dateien `camera-1-black.mp3` bis `camera-3-black.mp3`)
7. "Camera one is back", "Camera two is back", "Camera three is back" (Dateien `camera-1-back.mp3` bis `camera-3-back.mp3`)
8. "No marks" (Datei `no-marks.mp3`), "One mark", "Two marks" bis "Nine marks" (Dateien `marks-1.mp3` bis `marks-9.mp3`)
9. "Double", "Triple", "Inner", "Outer", "Bull"

Zum Ablesen, eine Ansage je Zeile:

```sh
uv run python tools/cut_calls.py --list
```

Spielernamen nicht aufnehmen. Vor einem Commit der MP3-Dateien bedenken: Das Repo ist öffentlich, eine selbst gesprochene Stimme bleibt dauerhaft in der Historie.

## Mit künstlicher Stimme

Statt selbst zu sprechen: `tools/speak_calls.py` erzeugt die Aufnahmen lokal mit [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Gewichte unter Apache-2.0), Stimme `bm_george` (männlich, britisches Englisch).

```sh
uv run tools/speak_calls.py                  # ganze Liste -> data/ansagen/ki-alle.wav
uv run tools/speak_calls.py 57 game-on       # einzelne Ansagen -> ki-57.wav, ki-game-on.wav
```

4, 6 und 8 sind allein gesprochen unverständlich. Das Skript spricht dafür je einen Satz (bei der 4 mit vorgegebener Lautschrift), verwendet nur das letzte Wort und setzt den Zufall fest (`SENTENCES`, `SEED`). Nach einem Wechsel von Stimme oder Modell neu anhören.

Danach wie unten schneiden, das Skript nennt den Befehl je Datei. Der erste Aufruf lädt die Pakete und das Modell von Hugging Face nach `data/kokoro/` (einige hundert MB, nicht in Git). Die Pakete gehören nicht zum Projekt, sie stehen im Kopf des Skripts.

## Aufnehmen

- Ruhiger Raum, gleicher Abstand zum Mikrofon, z. B. Sprachmemos am Handy.
- Nach jeder Ansage etwa 1 s Pause, innerhalb einer Ansage nicht stocken.
- Am besten in Abschnitten, etwa "No score!" bis 60, 61 bis 120, 121 bis "Bull".
- Verhaspelt: die Aufnahme neu beginnen oder die falschen Stücke vorher in einem Audioeditor herausschneiden.
- Aufnahmen nach `data/ansagen/` legen (nicht in Git).

## Schneiden

Je Aufnahme den Abschnitt als `DATEI=VON..BIS` angeben. `VON` und `BIS` sind Zahlen oder `no_score`, `game-on`, `game-shot`, `match`, `du-brauchst`, `camera-1-black` bis `camera-3-back`, `no-marks`, `marks-1` bis `marks-9`, `double`, `triple`, `inner`, `outer`, `bull`. Ohne Angabe deckt die Datei die ganze Liste ab.

```sh
uv run python tools/cut_calls.py data/ansagen/teil1.m4a=no_score..60 \
  data/ansagen/teil2.m4a=61..120 data/ansagen/teil3.m4a=121..bull
```

Das Skript entfernt die Stille am Rand und gleicht die Lautstärke an. Stimmt bei einer Aufnahme die Zahl der Stücke nicht, nennt es Soll und Ist und schreibt nichts, auch nicht für die anderen.

| Ist | Ursache | Abhilfe |
|---|---|---|
| zu wenig | Pausen zu kurz | `--pause 0.3` |
| zu wenig | lautes Grundrauschen | `--noise -30` (Standard -40 dB) |
| zu wenig | leise Ansagen gelten als Stille | `--noise -50` |
| zu viel | Stocken innerhalb einer Ansage | `--pause 0.8` |
| zu viel | Nebengeräusche | `--noise -30` oder herausschneiden |

## Prüfen

Stichproben anhören, vor allem die erste und letzte Datei je Abschnitt: Passt dort der Name zum Gesprochenen, stimmt auch die Reihenfolge dazwischen, sofern keine Ansage doppelt oder ausgelassen wurde. Auf dem Mac:

```sh
afplay src/finn_gewinnt/web/static/ansagen/60.mp3
```

## Einzelne ersetzen

Die Ansage allein neu aufnehmen und ihren Namen angeben, die anderen Dateien bleiben:

```sh
uv run python tools/cut_calls.py data/ansagen/neu.m4a=57
```

## Echte Aufnahmen für die 180

Die Clips in `src/finn_gewinnt/web/static/ansagen-echt/` sind echte Aufnahmen und liegen im Repo. Die Spielseite spielt die in `static/calls.js` aufgezählten: Ein weiterer Clip braucht dort einen Eintrag in `CLIPS`.
