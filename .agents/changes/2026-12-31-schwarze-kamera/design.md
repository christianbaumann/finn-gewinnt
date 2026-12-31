---
datetime: 2026-12-31T15:34:39+01:00
author: Christian Baumann
tags: [darts, live, kamera, ansagen]
---

# Schwarze Kamera melden

## Ziel

Liefert eine Kamera nur schwarze Bilder, sagt `live` das sichtbar und hörbar. Die Erkennung läuft mit den übrigen weiter.

**Nicht dabei:** Ursache klären, Kamera automatisch neu öffnen, Änderungen an der Kalibrierseite.

## Ausgangslage

Quelle: Backlog-Eintrag "Kamera liefert nur schwarze Bilder" (Commit `1176283`): Ursache klären, die Live-Anzeige meldet eine schwarze Kamera als solche.

| Befund | Beleg |
|---|---|
| cam1 lieferte am 2026-12-31 von 12:20 bis 12:24 Bilder, in denen jeder Pixel exakt 0 ist | `tests/fixtures/corrected/20261231-1220*`, `-1223*`, `-1224*` |
| Abgedeckte Linse oder dunkler Raum hätten Rauschen: sehr wahrscheinlich Kamera, USB oder Treiber | Höchstwert 0 |
| Ab 12:43 wieder normal (neue Sitzung), nichts von Hand geändert. Ursache offen | Aufnahme 001 |
| cam1 war schon ausgeschlossen, als "verrutscht" mit Link zur Neukalibrierung | `meta.json`: `changed` = cam2, cam3 |
| Beim Start prüft `LiveCameras` nur die Bildgröße | `cameras/live.py` |

## Ablauf

```
Bild je Kamera
   │
   ├─ jeder Pixel 0 ──► Scene.black ──► nicht ausgewertet
   │                        ├─► roter Balken
   │                        ├─► Ansage "Camera one is black"
   │                        └─► Log-Warnung
   │
   └─ wieder ein Bild ──► Balken weg, Ansage "Camera one is back", Log-Warnung
                          zählt ab der nächsten leeren Scheibe
```

## Berührte Stellen

| Stelle | Änderung |
|---|---|
| `vision/scene.py` | `Scene.black` neben `Scene.moved` |
| `web/session.py` | `black` im Zustand, Ansagen bei Wechsel und Spielstart, Log |
| `web/calls.py`, `tools/cut_calls.py` | 6 neue Ansagen |
| `web/static/live.js`, `live.html` | roter Balken |
| `web/static/ansagen/`, `docs/ansagen.md` | 6 MP3, 176 wird 182 |

## Key Decisions

### Schwarz heißt: jeder Pixel 0

- **Decision:** `image.max() == 0`.
- **Reason:** Genau dieser Fehler wurde beobachtet, ein echtes Bild hat immer Rauschen.
- **Trade-offs:** Fast schwarze Bilder zählen nicht. Helligkeitsschwelle verworfen, sie träfe auch den dunklen Raum.

### Erkennung in `Scene`, nicht in `LiveCameras`

- **Decision:** `Scene.black` wirkt wie `moved`: Kamera wird nicht ausgewertet, aber sofort statt nach `ADOPT_S`. Unter `MIN_CAMERAS` wie heute keine Auswertung.
- **Reason:** Die übrigen zwei Kameras reichen für einen Treffer.
- **Trade-offs:** Fehler aus `LiveCameras` verworfen, er würde alle drei stoppen.

### Rückkehr zählt ab der nächsten leeren Scheibe

- **Decision:** Stecken Darts, bleibt die Kamera bis zum Ziehen oder "Nächste Aufnahme" ausgeschlossen. Bei leerer Scheibe übernimmt das nächste ruhige Bild Vergleichs- und Leerbild.
- **Reason:** Vergleichs- und Leerbild dieser Kamera sind schwarz. Sofortiges Mitzählen ergäbe "Hand im Bild", und das Ziehen würde nicht erkannt.
- **Trade-offs:** Bis zu einer Aufnahme nur zwei Kameras, obwohl der Balken schon weg ist.

### Roter Balken ohne Kalibrier-Link

- **Decision:** Stil wie bei fehlender Verbindung (`#connection`: `#b00020`, weiße Schrift). Text: "cam1 liefert nur schwarze Bilder und zählt nicht. USB-Kabel neu stecken oder neu starten."
- **Reason:** Neu kalibrieren hilft bei Schwarz nicht.
- **Trade-offs:** Die Abhilfe ist ungeprüft, weil die Ursache offen ist.

### Ansagen über den vorhandenen Weg

- **Decision:** "Camera one/two/three is black" und "... is back", Stimme `bm_george`, als MP3 über `CALLS`, `tools/speak_calls.py` und `CallLog`.
- **Reason:** Gleiche Stimme und Technik wie alle Ansagen ([docs/ansagen.md](../../../docs/ansagen.md)). Die Nummer nennt das betroffene Kabel.
- **Trade-offs:** Englisch statt Deutsch. Sprachausgabe des Browsers verworfen, andere Stimme je Gerät.

### Wann angesagt wird

- **Decision:** Auch ohne Spiel. "black" einmal beim Ausfall und bei jedem Spielstart, solange die Kamera schwarz ist. "back" sobald wieder ein Bild kommt.
- **Reason:** Beim Ausfall zum Programmstart ist die Seite oft noch nicht offen.
- **Trade-offs:** Ohne Spielstart bleibt dieser Fall nur sichtbar. Wiederholung in Intervallen verworfen, sie nervt. Gesperrter Ton: Freischaltknopf wie heute.

### Loggen statt Ursache jagen

- **Decision:** Warnung bei Beginn und Ende mit Kameraname und unique ID.
- **Reason:** Der nächste Ausfall soll Daten liefern.
- **Trade-offs:** Kein automatisches Neuöffnen (Wirkung ungeprüft), keine zusätzlichen Bilder (nur schwarz).

## Tests

| Ebene | Fälle |
|---|---|
| `Scene` (`tests/sequence.py`) | schwarz im Lauf, schwarz ab Start, Rückkehr mit und ohne Darts, weniger als 2 Kameras |
| `LiveSession` | `black` im Zustand, Ansagen bei Ausfall, Spielstart und Rückkehr |
| Browser | roter Balken erscheint und verschwindet |
