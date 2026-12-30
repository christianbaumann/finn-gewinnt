---
datetime: 2026-12-29T17:42:12+01:00
author: Christian Baumann
tags: [darts, synthetic-data, rendering, mitsuba, accuracy]
---

# Künstliche Würfe zum Verbessern der Erkennung

## Ziel

Fotorealistische Testbilder mit exakt bekanntem Einstich erzeugen, damit Schwachstellen finden und beheben. Die Erkennung soll mit beliebigen üblichen Steeldarts funktionieren, nicht nur mit den bisher geworfenen.

**Fertig, wenn:**

- Quote bei wie echt verteilten künstlichen Würfen mindestens 95 %, im Referenzsatz und bei den Varianten
- von den 347 echten Würfen keiner neu falsch, kein falscher Treffer "sicher"
- Quote der schwierigen künstlichen Würfe gestiegen, Ziel je Problemfall nach der ersten Messung
- 5 bis 10 künstliche Fälle laufen als Regressionstests
- echte Gegenprobe bestanden (siehe [Echte Gegenprobe](#echte-gegenprobe))

**Nicht dabei:** Hände, Personen, Lichtwechsel, andere Kamerapositionen oder Scheiben, KI-Training.

## Ausgangslage

`evaluate` über `data/turns`, `turns-check` und `turns-check2` am 2026-12-29: 333 von 347 richtig.

| Merkmal | Falsch |
|---|---|
| 3 Kameras mit Dartachse | 3 von 273 |
| 2 oder keine | 11 von 74 |
| Status "sicher" | 0 von 235 |

- Die Hälfte der 14 Fehler ist der dritte Dart. Enge Gruppen, Verdeckung und Scheibenrand sind schwierig, kommen aber selten vor.
- 24 von 119 Aufnahmen gesichtet: fast immer derselbe Dart (schwarzer Schaft, schwarz marmorierte Flights), einmal ein zweiter (glatte schwarze Flights, helles Barrel). Für andere Darts ist die Quote unbekannt.
- `src/finn_gewinnt/vision/dart_axis.py` enthält feste Pixelwerte wie `MAX_SHAFT_WIDTH_PX` und `JOIN_DISTANCE_PX`, die bei anderen Darts ungeprüft sind.

Messverfahren und Quoten: [docs/genauigkeit.md](../../../docs/genauigkeit.md). Erkennung: [Design der Darterkennung](design.md).

## Ablauf

```text
1. Echte Würfe nachbauen     -> Bilder und Fehlerbild wie echt?
        | nein: Modell nachbessern, sonst abbrechen
2. Künstliche Würfe erzeugen -> evaluate -> Fehler nach Problemfall und Darteigenschaft
3. Erkennung verbessern      -> Prüfung an den 347 echten Würfen
4. Typische Fälle            -> Regressionstests
5. Echte Gegenprobe
```

## Bildaufbau

```text
echtes Foto der leeren Scheibe  +  gerenderter Dart samt Schatten  =  Testbild
(Scheibe, Licht, Rauschen echt)    (für jede der 3 Kameras)           (Einstich bekannt)
```

- Eine 3D-Szene je Wurf, gerendert aus allen 3 Kameras: Die Bilder passen geometrisch zusammen.
- Mitsuba rendert nur die Darts. Den Schatten auf der Scheibe berechnet `compose.py` geometrisch aus ihren Umrissen, das spart ein zweites Rendern je Kamera. Sichtbar bleibt das Foto.
- Zugeschnittene Fotos bleiben außerhalb des Zuschnitts schwarz.
- Lichtrichtung aus den Schatten der echten Aufnahmen. Schärfe und Rauschen des Darts wie im Foto. Vorher- und Nachher-Bild rauschen unterschiedlich, wie bei echten Kameras.
- Leere Scheiben: aus den vorhandenen Aufnahmen, mit deren Kalibrierung.

### Kameralage

Zum Rendern braucht es Brennweite, Bildmittelpunkt und Lage. Die Homographie in `Calibration` beschreibt nur die Scheibenebene. Geprüft an den 9 gespeicherten Kalibrierungen, Abweichung zur Homographie:

| Annahme | Abweichung |
|---|---|
| Hauptpunkt in der Bildmitte, gemeinsame Brennweite 750 px | Median 0,7 bis 4,7 px, max. 26 px |
| Hauptpunkt je Kamera angepasst | unter 0,1 px |

- Horizontal liegt der angepasste Hauptpunkt je Kamera in allen Aufbauten fast gleich (x etwa 575, 622 und 633). Das spricht für einen echten Versatz.
- Brennweite und vertikaler Hauptpunkt gleichen sich aus: 700, 750 und 800 px passen gleich gut. Erst Darts, die aus der Ebene ragen, entscheiden darüber. Gemessen an 284 echten Darts: 725 px, das Minimum ist flach, 600 bis 800 px passen fast gleich gut.

## Dartmodell

Ein Modell aus Spitze, Barrel, Schaft und Flights mit einstellbaren Maßen, Farben und Drehung. Daraus zwei Sätze:

| Satz | Darts | Zweck |
|---|---|---|
| Referenz | marmorierter Dart, Maße aus den Kamerabildern geschätzt | Modell an echten Würfen prüfen, schwierige Lagen testen |
| Varianten | übliche Maße und Farben, je Aufnahme ein Typ | Schwächen bei anderen Darts finden |

Die Varianten decken gezielt ab:

- Flights: schwarz, weiß, rot, grün (Farben der Scheibe), bunt; schmal und groß
- Schaft: kurz und lang, dunkel und hell
- Barrel: dünn und dick, dunkel und hell

## Würfe

Je Satz 160 Aufnahmen mit 3 Darts, drei Viertel davon schwierig:

| Teil | Aufnahmen | Verteilung |
|---|---|---|
| schwierig | 120 | 20 je Problemfall |
| wie echt | 40 | Einstiche, Abstände und Neigung wie in den 347 Würfen |

Problemfälle:

1. höchstens 15 mm Abstand zum nächsten Dart
2. neuer Dart durch steckende verdeckt
3. Scheibenrand und Zahlenring
4. nahe am Draht
5. stark geneigt
6. steckender Dart angestoßen

Quoten getrennt nach Teil und Problemfall. "Wie echt" prüft das 95-%-Ziel, für die schwierigen gelten die Ziele unten.

Kein Dart steckt näher als 0,5 mm an der Drahtmitte, dort ist das Soll beliebig. Ein Kontrollsatz mit anderem Startwert wird nur gemessen, nie daran eingestellt.

### Ziele je Problemfall

Vom Nutzer am 2026-12-30 festgelegt. Beide Sätze zusammen, nur die Darts, die den Fall ausmachen. Quoten und Ursachen: [docs/genauigkeit.md](../../../docs/genauigkeit.md).

| Fall | Start | Ziel |
|---|---|---|
| eng | 69/80 | 75/80 |
| verdeckt | 34/40 | 35/40 |
| Rand | 111/120 | 117/120 |
| Draht | 114/120 | nicht sinken |
| geneigt | 113/120 | 116/120 |
| angestoßen | 30/40 | 34/40 |
| wie echt, je Satz | Referenz 116/120, Varianten 109/120 | mindestens 114/120 |
| falsch, aber "sicher" | 4 | 0 |

- Die Ziele gelten für die Sätze mit Startwert 1. Der Kontrollsatz darf je Fall nicht unter seinen eigenen Startwert fallen und nicht mehr falsche "sichere" haben (Start: 9), sonst vor dem PR beim Nutzer nachfragen.
- Fehlen Ziele, wird weiter nachgebessert, bis alle erreicht sind. Die Bedingungen für echte Würfe gelten dabei unverändert. Risiko: Die Erkennung passt sich stärker an die bekannten Würfe an, das zeigen erst Kontrollsatz und Gegenprobe.

## Echte Würfe nachbauen

Die echten Würfe mit bestätigter Position werden mit dem Referenzdart nachgerendert, Neigung und Drehung je Wurf an die Bilder angepasst.

Weiter geht es, wenn (Startwerte):

- der Nutzer die künstlichen Bilder für gut genug zur Fehlersuche hält (zuvor: für gleichwertig)
- der Anteil der Würfe mit 3 Dartachsen höchstens 10 Prozentpunkte vom echten abweicht (79 %)
- die Quote höchstens 3 Prozentpunkte von der echten abweicht (96 %)

Ergebnis: Beide Grenzen sind eingehalten, die Darts aber als künstlich erkennbar, und nur 6 der 14 echten Fehler treten auch künstlich auf. Der Nutzer entschied am 2026-12-30, weiterzumachen und parallel das Aussehen nachzubessern. Künstliche Quoten zeigen Schwachstellen, belegen aber keine 95 % im echten Spiel.

## Struktur

```text
tools/synth/
├── model.py       # gemeinsame Typen: DartSpec, Placement
├── dart_mesh.py   # DartSpec zu 3D-Körper
├── camera.py      # Brennweite, Hauptpunkt, Lage aus Calibration
├── compose.py     # Dart und Schatten ins Foto
├── throws.py      # Würfe wie echt und je Problemfall
├── variants.py    # Dartvarianten
├── rebuild.py     # echte Würfe nachbauen und vergleichen
├── generate.py    # Testsätze erzeugen
└── report.py      # Quote je Problemfall und Darteigenschaft
data/synth/<satz>-<teil>/  # Aufnahmen wie data/turns, nicht in Git
tests/fixtures/            # 5 bis 10 ausgewählte Fälle
```

```sh
uv run --group synth python -m tools.synth.generate ...
uv run finn-gewinnt evaluate --turns data/synth/<satz>-<teil>
```

Ein Paket statt einer Datei, damit die Tasks parallel laufen können.

### Schnittstellen

```python
@dataclass(frozen=True)
class DartSpec: ...    # Maße (mm) und Farben von Spitze, Barrel, Schaft, Flights; Flightform

@dataclass(frozen=True)
class Placement:
    point: BoardPoint  # Einstich
    tilt: float        # Grad gegen die Scheibennormale
    lean: float        # Richtung der Neigung, Grad im Uhrzeigersinn ab der 20
    spin: float        # Drehung um die eigene Achse, Grad

Darts = Sequence[tuple[DartSpec, Placement]]

def render_throw(photos: Images, calibrations: Mapping[str, Calibration], darts: Darts, *, seed: int | None = None) -> Images: ...
```

- Speichern über `storage.save_turn`, dadurch laufen `evaluate` und `recognize` unverändert.
- `generate.py` ergänzt danach je Aufnahme in `meta.json`: `"synth": {"part", "case", "spec", "seed", "makes_case", "source"}`. `part` ist `schwierig` oder `wie-echt`, `case` der Problemfall oder `null`, `spec` der `DartSpec` als Objekt, `makes_case` je Dart, ob er den Problemfall ausmacht, `source` die Aufnahme der leeren Scheibe. `report.py` liest nur das.

## Echte Gegenprobe

Teil von [Task 07](tasks/07-measure-accuracy.md):

1. 100 neue Würfe wie bisher geplant ([Verfahren](../../../docs/genauigkeit.md#messen)).
2. Dazu 2 bis 3 möglichst verschiedene andere Dartsätze, je ca. 30 Würfe.

30 Würfe je Satz zeigen grobe Schwächen, belegen aber keine 95 %.

## Key Decisions

### Schwachstellen finden, Tests als Nebenprodukt

- **Decision:** Die Bilder dienen der Fehlersuche. Daraus entstehen 5 bis 10 Regressionstests.
- **Reason:** Schwierige Lagen sind in echten Würfen selten, künstlich beliebig oft herstellbar.
- **Trade-offs:** Verworfen: andere Aufbauten prüfen (braucht volles 3D), KI-Modell trainieren (Vorgabe "ohne KI").

### Echtes Foto plus gerenderter Dart

- **Decision:** Nur Dart und Schatten werden gerendert, die Scheibe ist ein Foto.
- **Reason:** Scheibe, Drähte und Raumlicht sind damit echt, Fotos und Kalibrierung vorhanden.
- **Trade-offs:** Nur vorhandene Kamerapositionen. Verworfen: volles 3D (mehr Aufwand, weniger echt), KI-Bildgenerator (Einstich unbekannt, 3 Ansichten passen nicht zusammen).

### Mitsuba als Renderer

- **Decision:** [Mitsuba](https://mitsuba.readthedocs.io/) in einer eigenen optionalen Abhängigkeitsgruppe `synth`.
- **Reason:** Physikalisch berechnetes Licht, 55 MB, läuft mit der Python-Version des Projekts.
- **Trade-offs:** Noch nicht ausprobiert. Verworfen: Blender (`bpy` 5.3.1: 254 MB, nur Python 3.13), Zeichnen mit OpenCV (nicht fotorealistisch).

### Zuerst echte Würfe nachbauen

- **Decision:** Ohne bestandenen Vergleich mit echten Würfen keine weiteren Schritte.
- **Reason:** Sonst wird die Erkennung an Fehler des Renderers angepasst.
- **Trade-offs:** Das Vorhaben kann hier enden.

### Beliebige Darts sind ein gleichwertiges Ziel

- **Decision:** Eigener Variantensatz mit eigenem 95-%-Ziel und Quote je Eigenschaft.
- **Reason:** Vorgabe des Nutzers. Die echten Würfe zeigen fast nur einen Darttyp.
- **Trade-offs:** Vor der Gegenprobe gibt es kaum echte Vergleichswürfe für Varianten.

### Keine Sonderbehandlung je Darttyp

- **Decision:** Eine Erkennung für alle Darts, keine Auswahl durch den Nutzer.
- **Reason:** Sonderregeln versagen beim nächsten unbekannten Dart.
- **Trade-offs:** Schwellwerte sind ein Kompromiss für alle Typen.

### Maße des Referenzdarts schätzen

- **Decision:** Maße aus den Kamerabildern, keine Messung nötig.
- **Reason:** Der Nutzer hat verschiedene Darts, feste Maße lösen das nicht.
- **Trade-offs:** Ungenauer. Maße und Foto des marmorierten Darts können Schritt 1 verbessern.

### Drei Viertel schwierige Würfe

- **Decision:** 2 Sätze mit je 120 schwierigen und 40 wie echt verteilten Aufnahmen, über einen Startwert reproduzierbar.
- **Reason:** Bei schwierigen Würfen treten die meisten Fehler auf. 120 Darts wie echt genügen für die Prüfung des 95-%-Ziels.
- **Trade-offs:** Die Gesamtquote sagt nichts über das echte Spiel, daher getrennte Quoten. Ca. 8 GB in `data/`. Einzelne Darteigenschaften haben nur kleine Fallzahlen, bei Auffälligkeiten gezielt nachlegen. Tausende erst, wenn sich nichts mehr zeigt.

### Echte Würfe entscheiden über Änderungen

- **Decision:** Eine Änderung bleibt, wenn die Quote der schwierigen Würfe steigt, die der wie echt verteilten nicht sinkt, kein echter Wurf neu falsch und kein falscher Treffer "sicher" ist.
- **Reason:** Die künstliche Quote allein optimiert auf den Renderer.
- **Trade-offs:** Auch die 347 Würfe sind bekannt, die Gegenprobe bleibt nötig.

### Regressionstests zugeschnitten

- **Decision:** Wenige Fälle, auf die Scheibe zugeschnitten, ohne Personen im Bild.
- **Reason:** Größe des Repositorys und Datenschutz.
- **Trade-offs:** Knapp 1 MB je Bild. Der Hintergrund außerhalb des Zuschnitts fehlt.

## Risiken

| Risiko | Umgang |
|---|---|
| Künstliche Darts wirken anders als echte | Vergleich in Schritt 1, sonst Abbruch |
| Kameralage stimmt nur in der Scheibenebene | Brennweite und Hauptpunkt an echten Darts bestimmen |
| Erkennung passt sich an künstliche Bilder an | 347 echte Würfe als Bedingung, danach Gegenprobe |
| Varianten entsprechen keinen echten Darts | Übliche Maße verwenden, Gegenprobe mit anderen Dartsätzen |

## Verweise

- [DeepDarts](https://arxiv.org/abs/2105.09880): KI-Erkennung mit echten Fotos, 94,7 % richtige Gesamtpunkte, bei wenig Daten und wechselnden Winkeln 84,0 %. Eine Arbeit mit gerenderten Dartbildern ergab eine kurze Suche nicht.
- [Mitsuba auf PyPI](https://pypi.org/project/mitsuba/), [bpy auf PyPI](https://pypi.org/project/bpy/)
