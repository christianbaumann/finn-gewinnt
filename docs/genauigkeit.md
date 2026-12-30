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
| 3 Kameras mit Dartachse | 273 (78,7 %) | 264 (76,1 %) | 10 Punkte |
| Richtig | 333 (96,0 %) | 327 (94,2 %) | 3 Punkte |
| davon unkorrigiert (315) | 312 | 305 | |
| davon korrigiert (32) | 21 | 22 | |

Belastbarkeit:

- Nur 14 echte Fehler. Bis zur 3-Punkte-Grenze sind 4 Würfe Reserve.
- Gepaartes 95-%-Intervall der Abweichung: -4,0 bis +0,5 Punkte, die Grenze liegt darin.
- Darstellung und Anpassung wurden an denselben Würfen nachgebessert.
- Nur 9 der 14 echten Fehler scheitern auch nachgebaut, 2 davon mit derselben Antwort. 11 Würfe scheitern nur nachgebaut, 5 nur echt.
- Der Einstich der unkorrigierten Würfe liegt manchmal um Zentimeter neben dem sichtbaren Dart, der Nachbau dann auch.
- Einen zweiten Dart (glatte schwarze Flights) in einigen Aufnahmen baut der Referenzdart nicht nach.

### Aussehen

Gemessen an 40 Darts, an denen eingestellt wurde, und an 40 anderen zur Kontrolle, beide mit gleichem Bild. Mittlerer Abstand von Flügel, Schaft und Barrel zum echten Dart, ursprünglicher Stand → jetzt (40 andere Darts, Grauwerte und Lab-Farbe):

| | cam1 | cam2 | cam3 |
|---|---|---|---|
| Helligkeit, dunkle Stellen (10. Perzentil) | 6 → 6 | 7 → 5 | 13 → 3 |
| Helligkeit, Median | 22 → 10 | 12 → 3 | 23 → 7 |
| Helligkeit, helle Stellen (90. Perzentil) | 49 → 41 | 27 → 13 | 17 → 12 |
| Farbe, rot/grün | 1,4 → 1,9 | 3,9 → 0,8 | 2,6 → 0,8 |
| Farbe, blau/gelb | 3,5 → 1,5 | 4,8 → 1,1 | 5,2 → 1,2 |
| Feinstruktur | 1,8 → 1,7 | 2,4 → 2,7 | 3,0 → 3,2 |
| Kantenbreite in px, echt / ursprünglich / jetzt | 2,6 / 2,6 / 2,6 | 2,4 / 2,6 / 2,4 | 2,9 / 2,7 / 3,1 |

Schlechter als ursprünglich: rot/grün in cam1, Feinstruktur in cam2 und cam3. In cam1 bleiben die hellen Stellen deutlich zu dunkel. Farbsäume sind nicht nachgebildet: An den Kanten der echten Darts liegen die Farbkanäle deckungsgleich (unter 0,05 px).

Schwarzpunkt und Unschärfe sind an diesem Aufbau gemessen, die Unschärfe hängt an den Namen `cam1` bis `cam3`. In der ersten Blindprobe ordnete ein unbeteiligter Prüfer alle 20 Ausschnitte richtig zu. Die zweite, nach der Nachbesserung, steht aus.

```sh
uv run --group synth python -m tools.synth.rebuild data/turns data/turns-check data/turns-check2 --out <Ordner>
```
