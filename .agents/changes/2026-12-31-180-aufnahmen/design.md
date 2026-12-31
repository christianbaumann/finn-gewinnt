---
datetime: 2026-12-31T11:14:36+01:00
author: Christian Baumann
tags: [darts, ansagen, ton, einstellung]
---

# Echte Aufnahmen für die 180

## Ziel

Bei einer 180 spielt wahlweise die KI-Stimme oder zufällig eine echte Aufnahme.

**Nicht dabei:** echte Aufnahmen für andere Ansagen, Hochladen oder Verwalten von Clips in der Oberfläche, weitere Einstellungen.

## Ausgangslage

| Befund | Folge |
|---|---|
| `web/calls.py` legt fest, was wann gesagt wird, `static/calls.js` spielt nur `ansagen/<Datei>` ab | nur die Wahl der Datei ist neu |
| 180 kommt aus `ansagen/180.mp3` (1,4 s, `bm_george`, [docs/ansagen.md](../../../docs/ansagen.md)) | bleibt Standard und Rückfall |
| Es gibt noch keine Einstellung für den Ton | neue Auswahl |
| Das Repo ist öffentlich | Ablage der Clips |

## Quelle

[Russ Bray 180 CHALLENGE](https://youtube.com/shorts/eUAnYixvcGQ), talkSPORT Darts, 21 s: Wer hält "180" länger?

| Clip | Schnitt | Dauer | Stimme | Inhalt |
|---|---|---|---|---|
| `180-1.mp3` | 3,29 bis 4,10 s | 0,8 s | Reporter | kurz, als Frage |
| `180-2.mp3` | 4,19 bis 9,72 s | 5,5 s | Reporter | lang gezogen |
| `180-3.mp3` | 9,75 bis 16,08 s | 6,3 s | Russ Bray | lang gezogen |

Grenzen per Spektrogramm und Transkription bestimmt, **noch nicht angehört**.

Nachschneiden (`yt-dlp -f bestaudio`), je Clip mit Start und Ende aus der Tabelle:

```sh
ffmpeg -i source.webm -af "atrim=start=3.29:end=4.10,asetpts=PTS-STARTPTS,loudnorm=I=-18:TP=-1,aresample=44100" \
  -ac 1 -codec:a libmp3lame -q:a 4 data/ansagen-echt/180-1.mp3
```

## Ablauf

```text
web/calls.py               static/calls.js
  "180.mp3" --/api/state-->  Auswahl "Echte Aufnahme" und Clips vorhanden?
                               nein -> ansagen/180.mp3
                               ja   -> ansagen-echt/180-<Zufall>.mp3
                                          ^
web/live_app.py                           |
  Liste und Dateien aus data/ansagen-echt/
```

## Betroffen

| Datei | Änderung |
|---|---|
| `web/live_app.py` | `GET /api/recordings` (Namen `180-*.mp3`, ohne Ordner leer), `GET /ansagen-echt/{name}` (nur gelistete Namen) |
| `web/server.py`, `cli.py` | Ordner `DATA_DIR / "ansagen-echt"` durchreichen |
| `static/live.html` | Auswahl in der Kopfzeile |
| `static/calls.js` | Liste beim Laden holen, bei `180.mp3` Datei wählen, Auswahl merken |
| `docs/ansagen.md`, `docs/bedienung.md`, `README.md` | Ablage, Auswahl, Kopieren auf den Windows-Rechner |
| `tests/test_web.py`, `tests/test_browser.py` | Routen (auch fehlender Ordner, fremder Name); Auswahl bleibt nach Neuladen, Zufall, Rückfall |

`web/calls.py` bleibt unverändert.

## Key Decisions

### Clips

- **Decision:** alle 3, ungekürzt
- **Reason:** alle sind "180", der lange Ruf ist der Spaß
- **Trade-offs:** `180-1` klingt nach Frage. Nach `180-2`/`180-3` warten folgende Ansagen ("You require") bis zu 6 s; "Beenden" und "Rückgängig" brechen den laufenden Ton nicht ab

### Ablage außerhalb von Git

- **Decision:** `data/ansagen-echt/`, auch in der Simulation (deren Spiele liegen unter `data/simulation/`)
- **Reason:** fremdes Material mit Stimmen echter Personen; im öffentlichen Repo bliebe es in der Historie und könnte eine Löschforderung auslösen
- **Trade-offs:** nach einem Klon fehlen die Clips, auf den Windows-Rechner von Hand kopieren, neue Routen nötig. Verworfen: `web/static/ansagen/` in Git

### Einstellung im Browser

- **Decision:** "180: KI-Stimme / Echte Aufnahme", Standard KI-Stimme, in `localStorage`
- **Reason:** der Browser spielt den Ton, kein Schreib-Endpunkt nötig
- **Trade-offs:** gilt je Browser. Verworfen: `data/settings.json` auf dem Server

### Auswahl in der Kopfzeile

- **Decision:** immer sichtbar
- **Reason:** auch während des Spiels änderbar
- **Trade-offs:** mehr in der Kopfzeile. Verworfen: in "501 spielen", das im Spiel ausgeblendet ist

### Zufall und Rückfall

- **Decision:** gleichverteilter Zufall im Browser; ohne Clips spielt die KI-Stimme
- **Reason:** einfachste Lösung, kein Gerät bleibt bei der 180 stumm
- **Trade-offs:** derselbe Clip kann zweimal folgen. Ohne Clips ist die Auswahl "Echte Aufnahme" wirkungslos, ohne Hinweis. Neue Clips gelten nach dem Neuladen der Seite

## Umsetzung

- Branch `2026-12-31-180-aufnahmen` nach [Auslieferung](../../../.claude/rules/delivery-workflow.md), PR nach `main`
- Der Branch `2026-12-31-double-out-setting` ändert auch `web/live_app.py` und `tests/test_browser.py`: Konflikte möglich
