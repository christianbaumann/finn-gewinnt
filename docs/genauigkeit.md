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

Alle 347 Würfe von oben mit dem Referenzdart nachgebaut, Lage je Dart an die Änderung im Bild angepasst (nicht an die Erkennung), beide mit `evaluate` und denselben Kameras ausgewertet. Echt sind es damit 333 richtige statt 336, weil ältere Aufnahmen nur die damals ausgewerteten Kameras nennen.

| | echt | nachgebaut | Grenze der Abweichung |
|---|---|---|---|
| 3 Kameras mit Dartachse | 273 (78,7 %) | 276 (79,5 %) | 10 Punkte |
| Richtig | 333 (96,0 %) | 325 (93,7 %) | 3 Punkte |

Von 14 echt falschen scheitern 10 auch nachgebaut, dazu 12, die echt richtig sind.

- Bei 32 korrigierten oder ergänzten Würfen ist der Einstich nur als Klick ins Feld bekannt. Er wird mit angepasst, ohne das Feld zu verlassen. Bleibt er am Klick, sind 329 richtig (94,8 %) und 280 haben 3 Dartachsen.
- Die Quote hält die Grenze nur knapp: Ein Wurf mehr sind 0,3 Punkte.
- Mit allen Kameras: echt 336 (96,8 %), nachgebaut 332 (95,7 %).
- Einen zweiten Dart (glatte schwarze Flights) in einigen Aufnahmen baut der Referenzdart nicht nach.

```sh
uv run --group synth python -m tools.synth.rebuild data/turns data/turns-check data/turns-check2 --out <Ordner>
```
