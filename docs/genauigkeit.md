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
