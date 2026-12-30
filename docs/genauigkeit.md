# Genauigkeit

Ziel: mindestens 95 % richtige Felder bei 100 Würfen, Ergebnis unter 1 s je Dart.

## Messen

1. Mit `uv run finn-gewinnt live` spielen, bei verschiedenem Tageslicht. Jede Aufnahme vor dem Ziehen korrigieren und bestätigen: übersehene Darts ergänzen, falsche Treffer richtig setzen.
2. `uv run finn-gewinnt evaluate` erkennt alle bestätigten Aufnahmen aus den gespeicherten Bildern neu (anderer Ort: `--turns`).
3. Nach Änderungen an der Erkennung mit 100 neuen Würfen gegenprüfen, je Prüfung ein neuer Ordner: `live --turns data/turns-check3`, dann `evaluate --turns data/turns-check3`.

Ausgabe: Quote, Zeit bis zum Ergebnis, Fehler nach Status, Kamerazahl und Abstand zur Feldgrenze, Fehlerliste. Unter 95 % endet der Befehl mit Fehlercode.

Zählweise:

- `unklar` und übersehene Darts zählen als falsch.
- Ergänzte Abpraller und gelöschte Treffer zählen nicht als Wurf. Ein erkannter Dart, der auf "Abpraller" gesetzt wird, zählt als falsch.
- Nach dem Bestätigen geänderte, nicht erneut bestätigte Aufnahmen fehlen in der Quote, ihre Anzahl wird ausgegeben.

## Ergebnis 2026-12-29

Winmau Blade 6, 3 Kameras OV9732 mit 1280x720.

Erste Messung: 175 von 191 Würfen richtig (91,6 %), Ergebnis nach höchstens 0,50 s.

| Kameras mit Dartachse | Falsch |
|---|---|
| 3 | 1 von 148 |
| 2 oder keine | 15 von 43 |

Hauptursachen:

- Die dritte Kamera fällt aus: Ragt ein Dart in ihrem Bild über die Scheibe hinaus, liegt innerhalb der Scheibe zu wenig Änderung.
- Die verbleibenden zwei Linien sind fast parallel oder eine ist falsch, weil Flights den Schaft verdecken.
- 5 Fehler sind Darts neben dem Double-Ring.

Danach in vier Runden verbessert: alle Kameras auswerten; Darts neben der Wertung und knapp neben der Scheibe suchen; angestoßene steckende Darts ausblenden; Linien verwerfen, die ein steckender Dart aus Sicht der Kamera nicht haben kann. "Heute": dieselben Bilder mit dem aktuellen Stand und allen Kameras.

| Würfe | Beim Werfen | Heute |
|---|---|---|
| 191 (erste Messung) | 175 (91,6 %) | 186 |
| 70 | 64 (91,4 %) | 68 |
| 86 | 76 (88,4 %) | 82 |
| 347 gesamt | 315 (90,8 %) | 336 (96,8 %) |

Alle diese Würfe dienten zum Nachbessern, die Gegenprobe mit neuen steht aus. `evaluate` zeigt für die erste Messung 183, weil diese Aufnahmen nur die damals ausgewerteten Kameras nennen.

## Künstliche Würfe im Vergleich

Alle 347 Würfe von oben mit dem Referenzdart nachgebaut, beide mit `evaluate` und denselben Kameras ausgewertet. Echt sind es damit 333 richtige statt 336, weil ältere Aufnahmen nur die damals ausgewerteten Kameras nennen.

Nicht alles am Nachbau ist von der Erkennung unabhängig: Bei 315 unkorrigierten Würfen ist der Einstich der Punkt, den die Erkennung beim Werfen fand, an das Bild angepasst sind nur Neigung und Drehung. Bei 32 korrigierten oder ergänzten ist nur das Feld bekannt, dort ist auch der Einstich angepasst.

| | echt | nachgebaut | Grenze der Abweichung |
|---|---|---|---|
| 3 Kameras mit Dartachse | 273 (78,7 %) | 274 (79,0 %) | 10 Punkte |
| Richtig | 333 (96,0 %) | 331 (95,4 %) | 3 Punkte |
| davon unkorrigiert (315) | 312 | 306 | |
| davon korrigiert (32) | 21 | 25 | |

Belastbarkeit:

- Nur 14 echte Fehler. Bis zur 3-Punkte-Grenze sind 8 Würfe Reserve.
- Gepaartes 95-%-Intervall der Abweichung: -2,7 bis +1,5 Punkte, die Grenze liegt darin.
- Darstellung und Anpassung wurden an denselben Würfen nachgebessert.
- Nur 8 der 14 echten Fehler scheitern auch nachgebaut, 5 davon mit derselben Antwort. 8 Würfe scheitern nur nachgebaut, 6 nur echt.
- Der Einstich der unkorrigierten Würfe liegt manchmal um Zentimeter neben dem sichtbaren Dart, der Nachbau dann auch.
- Einen zweiten Dart (glatte schwarze Flights) in einigen Aufnahmen baut der Referenzdart nicht nach.

### Aussehen

Gemessen an 40 Darts, je Kamera und Teil (Flügel, Schaft, Barrel), echt gegen künstlich. Mittlerer Abstand der drei Teile vom echten Dart, vor und nach der Nachbesserung des Aussehens, Grauwerte und Lab-Farbe:

| | cam1 | cam2 | cam3 |
|---|---|---|---|
| Helligkeit, Median | 21 → 11 | 11 → 3 | 24 → 6 |
| Helligkeit, helle Stellen (90. Perzentil) | 41 → 29 | 26 → 10 | 19 → 16 |
| Helligkeit, dunkle Stellen (10. Perzentil) | 8 → 10 | 7 → 10 | 14 → 5 |
| Farbe, blau/gelb | 3 → 2 | 5 → 1 | 5 → 2 |
| Kantenbreite in px, echt / vorher / jetzt | 2,6 / 2,6 / 2,7 | 2,4 / 2,6 / 2,4 | 3,0 / 2,6 / 3,1 |

Die dunklen Stellen von cam1 und cam2 sind jetzt zu hell. Kantenbreite und Schwarzpunkt sind an diesem Aufbau gemessen, die Unschärfe ist je Kameraname festgelegt. Ob ein Mensch die Darts noch als künstlich erkennt, ist offen: Die Blindprobe steht aus.

```sh
uv run --group synth python -m tools.synth.rebuild data/turns data/turns-check data/turns-check2 --out <Ordner>
```
