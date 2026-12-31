---
datetime: 2026-12-31T18:55:00+01:00
author: Christian Baumann
tags: [vision, detection, accuracy, data]
---

# Achse am Barrel und sichtbare Stahlspitze

## Ziel

- `real-beside-stuck-3` (Nr. 7) liest 13 statt T13
- D20 in `data/turns/20261229-151749-012`, Dart 3, zählt auch in der Auswertung richtig

Vorgänger: [Falsch gelesene Würfe korrigieren](../2026-12-31-fix-misread-throws/design.md), Messwerte in [`genauigkeit.md`](../../../docs/genauigkeit.md#falsch-gelesene-würfe-2026-12-31).

**Nicht dabei:** Hinweis in der Live-Ansicht, wenn ein Dart nicht erkannt wurde, siehe [Backlog](../../../backlog.md#nicht-erkannter-dart-ohne-hinweis).

## Befund D20: alte Daten, kein Fehler der Erkennung

```text
2026-12-29 15:11 bis 15:34   17 Würfe in data/turns mit nur 2 Kameras in "changed" gespeichert
2026-12-29 16:00             e861603: alle nicht verrutschten Kameras werden ausgewertet
heute                        evaluate rechnet die 17 Würfe weiter mit 2 Kameras nach
```

Im D20-Wurf fehlt cam3. Genau sie zeigt die Spitze im roten Double.

| Echte Würfe, heutiger Code | gespeicherte Kameras | alle 3 Kameras |
|---|---|---|
| `turns` | 185/191 | 190/191 |
| `turns-check` | 69/70 | 69/70 |
| `turns-check2` | 86/86 | 86/86 |
| gesamt | 340/347 | 345/347 |
| falsch mit "sicher" | 0 | 0 |

- 5 Würfe werden richtig, keiner wird falsch
- Keine der 17 weggelassenen Kameras war verrutscht: 0,0 px Versatz zum zeitlich nächsten Wurf mit allen Kameras
- Es bleiben 2 falsche: `turns` 20261229-152512-030 Dart 3 (0 wird 5), `turns-check` 20261229-160904-022 Dart 2 (T15 wird 15)

## Befund Nr. 7: zwei Achsen falsch

Die Spitze steckt weniger als 1 mm neben dem inneren Draht der T13 (96,5 mm von der Mitte).

| Kamera | sieht | Achse heute |
|---|---|---|
| cam1 | Schaft und Barrel | richtig |
| cam2 | Barrel und Spitze, klar in der 13 | folgt dem Flügelrand, das Barrel (kleinere Flecken) bleibt unbeachtet |
| cam3 | kurzes Stück Schaft, Spitze verdeckt | schief, Flights ziehen die Linie zur Seite |

| Achsen | Abstand zur Mitte | Feld |
|---|---|---|
| heute | 99,7 mm | T13 |
| cam2 von Hand richtig gesetzt | 97,1 mm | T13 |
| cam2 richtig, cam3 um 4 px verschoben | nicht notiert | 13 |
| Spitze in cam2, von Hand abgelesen | 96,1 mm | 13 |

Die Ursache im `xfail` ("cam3 etwa 6 px schief, auch ohne cam2 falsch") ist also nur die halbe.

## Lösung

Neu oder geändert im Ablauf der Erkennung:

```text
scene.recognize
├── find_dart_axis je Kamera            dart_axis.py
│   ├── _dart_pixels                    <- A: Barrel-Stücke vor Flügelrand (cam2)
│   └── _shaft_slices                   <- A: Schaft und Barrel vor Flights (cam3)
├── find_steel_tip je Kamera            <- B: neu, steel_tip.py
└── locate                              <- B: gesehene Spitze entscheidet nahe am Draht
```

**A, Achsen:** Welche Stücke die Richtung vorgeben, entscheidet nicht mehr allein die Größe des Flecks.

**B, Stahlspitze:** Die Achse endet meist vor der Spitze. Unter 1010 Achsen richtig erkannter Würfe liegt ihr Ende im Median 7,7 mm vor dem Treffer, nur 29 % enden höchstens 3 mm davor. In 90 % der Fälle fehlen höchstens 27 px in Verlängerung der Achse, dort wird gesucht.

```text
locate
  Treffer aus den Achsen bestimmen
  liegt er nicht nahe am Draht         -> unverändert
  keine Spitze gesehen                 -> unverändert
  Spitze passt nicht zu den Achsen     -> unverändert
  sonst                                -> Feld der Spitze, höchstens "knapp"
```

B wirkt nur mit A: Folgt die Achse dem Flügelrand, sucht B an der falschen Stelle. Entwickeln lässt sich die Suche schon vorher, an den Achsen richtig erkannter Würfe.

## Ergebnis

- A löst Nr. 7: 13, "knapp", unter Störungen in 33 von 40 Läufen richtig (vorher 4). An den übrigen echten Würfen ändert sich nichts
- B ist verworfen, siehe [Abbruch bei B](#abbruch-bei-b): `turns` fällt von 190 auf 187. Messwerte in [Task 05](tasks/05-let-steel-tip-decide-at-wire.md)
- Abweichung bei der Abnahme: `MIN_ALIGNMENT` in Grad statt am Kosinus um ±10 und ±20 % geändert. Am Kosinus wären 20 % 41°, dann `turns-check2` 85/86

## Ablauf

```text
01 Daten ──┬── 02 A: Achse cam2 ──┐
           └── 03 A: Achse cam3 ──┼── 05 B: Spitze entscheidet ── 06 Gesamtmessung
04 B: Spitze finden ──────────────┘
```

`data/` liegt nicht in Git: Schritt 1 ändert nur den Haupt-Checkout auf diesem Mac. `genauigkeit.md` nennt danach die berichtigten Zahlen, auch für den Stand vor den letzten Korrekturen (`a492bfb`).

## Abnahme

| Prüfung | Grenze |
|---|---|
| `real-*` | alle 8 richtig, sonst Nr. 7 `xfail` mit berichtigter Ursache |
| `turns`, `turns-check`, `turns-check2` | mindestens 190/191, 69/70, 86/86 |
| falsche Treffer mit "sicher" | 0 |
| neue Schwellwerte ±10 und ±20 %, einzeln und gemeinsam | Mindestwerte halten |
| gestörte Bilder (Verschiebung unter 1 px, Helligkeit, Rauschen, JPEG, Unschärfe) | nicht schlechter als vorher |
| `dart-*`, `synth-*` | weiter grün |
| Ergebnis je Dart samt 0,3 s Ruhe | unter 1 s, heute höchstens 0,71 s |

**Grenze der Aussage:** Alle Schwellwerte entstehen an denselben Würfen, an denen gemessen wird. Eine Gegenprobe mit neuen Würfen gehört nicht zu dieser Änderung.

## Key Decisions

### Alte Aufnahmen berichtigen

- **Decision:** `changed` der 17 Würfe in `data/turns` einmalig um die fehlende Kamera ergänzen, die `meta.json` vorher sichern
- **Reason:** Die Auswertung misst dann, was live heute geschieht. Die Kameras waren nicht verrutscht
- **Trade-offs:** Frühere Messwerte sind nicht mehr direkt vergleichbar. Verworfen: Sonderregel in `evaluate`, das wäre Code nur für alte Daten

### Umfang für Nr. 7

- **Decision:** A und B, die Wirkung von B wird gegen A allein gemessen
- **Reason:** cam2 allein reicht nicht, es fehlen 0,6 mm. Die sichtbare Spitze ist der direkteste Beleg am Draht
- **Trade-offs:** Mehr Aufwand für einen Wurf. Verworfen: nur A, nur die Ursache im Test berichtigen

### Ort der Spitzensuche

- **Decision:** eigenes Modul `vision/steel_tip.py`, `recognize` gibt gefundene Spitzen an `locate`
- **Reason:** `dart_axis.py` ist schon groß, die Suche hat eine eigene Aufgabe
- **Trade-offs:** `locate` bekommt einen weiteren Parameter. Verworfen: Suche in `dart_axis.py`

### Wann eine Spitze zählt

- **Decision:** nur nahe am Draht und nur, wenn sie zu den Achsen passt. Der Status bleibt höchstens "knapp"
- **Reason:** Richtige Würfe abseits des Drahts bleiben unberührt. In Nr. 7 liegt auch die Spitze nur 0,4 mm neben dem Draht
- **Trade-offs:** Grobe Achsfehler korrigiert B nicht. Verworfen: Spitze immer bevorzugen, Aufwertung auf "sicher"

### Abbruch bei B

- **Decision:** B kommt nur nach `main`, wenn es Nr. 7 robust löst oder bei echten oder gestörten Würfen mehr richtig macht als A allein. Sonst steht nur die Messung in `genauigkeit.md`
- **Reason:** Die Spitze ist wenige Pixel breit und auf dunklen Feldern kaum zu sehen. Draht, Schatten und alte Löcher sehen ähnlich aus
- **Trade-offs:** Der Aufwand für B kann ohne Code enden, auch die parallel entwickelte Suche entfällt dann. Verworfen: in jedem Fall mergen

### Nicht robust lösbar

- **Decision:** Nr. 7 bleibt `xfail(strict=True)` mit berichtigter Ursache
- **Reason:** Der Treffer ist schon heute "knapp", ein falscher Schwellwert schadet mehr Würfen
- **Trade-offs:** Der Wurf kann falsch bleiben. Verworfen: Schwellwerte auf diesen Wurf abstimmen
