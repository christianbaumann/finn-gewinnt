# Genauigkeit

Ziel: mindestens 95 % richtige Felder bei 100 Würfen, Ergebnis unter 1 s je Dart.

## Messen

1. Mit `uv run finn-gewinnt live` spielen, bei verschiedenem Tageslicht. Jede Aufnahme vor dem Ziehen korrigieren und bestätigen: übersehene Darts ergänzen, falsche Treffer richtig setzen.
2. `uv run finn-gewinnt evaluate` erkennt alle bestätigten Aufnahmen aus den gespeicherten Bildern neu (anderer Ort: `--turns`).
3. Nach Änderungen an der Erkennung mit 100 neuen Würfen gegenprüfen, je Prüfung ein neuer Ordner: `live --turns data/turns-check3`, dann `evaluate --turns data/turns-check3`.

Ausgabe: Quote, Zeit bis zum Ergebnis, Prüfhinweise ("bitte prüfen": Anzahl, Fehler ohne Hinweis, unnötige Hinweise auf richtigen Treffern je 100 Darts), Fehler nach Status, Kamerazahl und Abstand zur Feldgrenze, Fehlerliste. Unter 95 % endet der Befehl mit Fehlercode.

Zählweise:

- `unklar` und übersehene Darts zählen als falsch.
- Ergänzte Abpraller und gelöschte Treffer zählen nicht als Wurf. Ein erkannter Dart, der auf "Abpraller" gesetzt wird, zählt als falsch.
- Unbestätigte Aufnahmen (nur korrigiert, oder nach dem Bestätigen geändert) fehlen in der Quote, ihre Anzahl wird ausgegeben.
- Nachgeprüftes Soll: je Dart in `meta.json` `expected`, eine Liste von Feldern, auch leer. Ohne sie gilt das bestätigte Feld. Jedes Soll-Feld zählt als Wurf, auch in unbestätigten Aufnahmen, deren übrige Darts ohne Soll nicht zählen. Ein Treffer bei leerem Soll zählt getrennt als erfunden. Ein von Hand ergänzter Dart, der schon im Soll eines Doppelwurfs steht, bekommt `[]`.
- Würfe mit 2 und 3 auswertbaren Kameras werden getrennt ausgewiesen.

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

Danach in vier Runden verbessert: alle Kameras auswerten; Darts neben der Wertung und knapp neben der Scheibe suchen; angestoßene steckende Darts ausblenden; Linien verwerfen, die ein steckender Dart aus Sicht der Kamera nicht haben kann. Weitere Änderungen stehen in den Abschnitten am Ende. "Heute": dieselben Bilder mit dem aktuellen Stand und allen Kameras.

| Würfe | Beim Werfen | Heute |
|---|---|---|
| 191 (erste Messung) | 175 (91,6 %) | 190 |
| 70 | 64 (91,4 %) | 69 |
| 86 | 76 (88,4 %) | 86 |
| 347 gesamt | 315 (90,8 %) | 345 (99,4 %) |

Alle diese Würfe dienten zum Nachbessern, die Gegenprobe mit neuen steht aus.

## Künstliche Würfe im Vergleich

Alle 347 Würfe von oben mit dem Referenzdart nachgebaut, beide mit `evaluate` und denselben Kameras ausgewertet. Echt sind es damit 333 richtige statt damals 336, weil ältere Aufnahmen damals nur die beim Werfen ausgewerteten Kameras nannten ([inzwischen ergänzt](#berichtigte-aufnahmen)).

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

Schwarzpunkt und Unschärfe sind an diesem Aufbau gemessen, die Unschärfe hängt an den Namen `cam1` bis `cam3`. In der ersten Blindprobe ordnete ein unbeteiligter Prüfer alle 20 Ausschnitte richtig zu. Nach der Nachbesserung erneut: zweimal 20 von 20, die Darts bleiben erkennbar (gleichmäßiges Adernmuster ohne Glanz, mattes Barrel, schärfer als die Umgebung).

```sh
uv run --group synth python -m tools.synth.rebuild data/turns data/turns-check data/turns-check2 --out <Ordner>
```

## Ausgangsquote künstlicher Testsätze (2026-12-30)

Je Satz 120 schwierige und 40 wie echt verteilte Aufnahmen mit 3 Darts, Erkennung unverändert, kein Dart näher als 0,5 mm an der Drahtmitte. Startwert 1 dient der Fehlersuche, Startwert 2 ist der Kontrollsatz: nur messen, nie daran einstellen. Klammern: 95-%-Intervall in Prozent (Wilson). Die 3 Darts einer Aufnahme hängen zusammen, die Intervalle sind daher eher zu eng. Die Quoten zeigen Schwachstellen, sie belegen nichts über das echte Spiel.

| Teil | Referenz | Varianten | Kontrolle Referenz | Kontrolle Varianten |
|---|---|---|---|---|
| wie echt | 116/120 = 96,7 % (92-99) | 109/120 = 90,8 % (84-95) | 117/120 = 97,5 % (93-99) | 113/120 = 94,2 % (88-97) |
| schwierig | 334/360 = 92,8 % (90-95) | 331/360 = 91,9 % (89-94) | 340/360 = 94,4 % (92-96) | 323/360 = 89,7 % (86-92) |

Echt, gleicher Stand: 333/347 = 96,0 %.

### Je Problemfall

"Aufnahme": alle 3 Darts. "Fall-Darts": nur die, die den Fall ausmachen (eng: Dart 2 und 3; verdeckt: Dart 3; angestoßen: der stoßende Dart; sonst alle, dort gleich "Aufnahme").

| Fall | Referenz, Aufnahme | Referenz, Fall-Darts | Varianten, Aufnahme | Varianten, Fall-Darts | Fall-Darts, beide Sätze |
|---|---|---|---|---|---|
| eng | 52/60 = 86,7 % (76-93) | 32/40 = 80,0 % (65-90) | 57/60 = 95,0 % (86-98) | 37/40 = 92,5 % (80-97) | 69/80 = 86,2 % (77-92) |
| verdeckt | 58/60 = 96,7 % (89-99) | 18/20 = 90,0 % (70-97) | 52/60 = 86,7 % (76-93) | 16/20 = 80,0 % (58-92) | 34/40 = 85,0 % (71-93) |
| Rand | 57/60 = 95,0 % (86-98) | wie Aufnahme | 54/60 = 90,0 % (80-95) | wie Aufnahme | 111/120 = 92,5 % (86-96) |
| Draht | 56/60 = 93,3 % (84-97) | wie Aufnahme | 58/60 = 96,7 % (89-99) | wie Aufnahme | 114/120 = 95,0 % (90-98) |
| geneigt | 55/60 = 91,7 % (82-96) | wie Aufnahme | 58/60 = 96,7 % (89-99) | wie Aufnahme | 113/120 = 94,2 % (88-97) |
| angestoßen | 56/60 = 93,3 % (84-97) | 17/20 = 85,0 % (64-95) | 52/60 = 86,7 % (76-93) | 13/20 = 65,0 % (43-82) | 30/40 = 75,0 % (60-86) |

Kontrollsatz:

| Fall | Referenz, Aufnahme | Referenz, Fall-Darts | Varianten, Aufnahme | Varianten, Fall-Darts | Fall-Darts, beide Sätze |
|---|---|---|---|---|---|
| eng | 57/60 = 95,0 % (86-98) | 37/40 = 92,5 % (80-97) | 54/60 = 90,0 % (80-95) | 35/40 = 87,5 % (74-95) | 72/80 = 90,0 % (81-95) |
| verdeckt | 56/60 = 93,3 % (84-97) | 19/20 = 95,0 % (76-99) | 56/60 = 93,3 % (84-97) | 17/20 = 85,0 % (64-95) | 36/40 = 90,0 % (77-96) |
| Rand | 58/60 = 96,7 % (89-99) | wie Aufnahme | 50/60 = 83,3 % (72-91) | wie Aufnahme | 108/120 = 90,0 % (83-94) |
| Draht | 57/60 = 95,0 % (86-98) | wie Aufnahme | 58/60 = 96,7 % (89-99) | wie Aufnahme | 115/120 = 95,8 % (91-98) |
| geneigt | 59/60 = 98,3 % (91-100) | wie Aufnahme | 56/60 = 93,3 % (84-97) | wie Aufnahme | 115/120 = 95,8 % (91-98) |
| angestoßen | 53/60 = 88,3 % (78-94) | 15/20 = 75,0 % (53-89) | 49/60 = 81,7 % (70-89) | 15/20 = 75,0 % (53-89) | 30/40 = 75,0 % (60-86) |

Am Rand ist meist das Soll 0: bei 109 der 120 Rand-Darts (Kontrollsatz: 100). Alle 9 falschen Rand-Darts (Startwert 1) haben Soll 0.

### Je Darteigenschaft (nur Varianten)

| Eigenschaft | Wert | schwierig | wie echt | Kontrolle schwierig | Kontrolle wie echt |
|---|---|---|---|---|---|
| Flightfarbe | schwarz | 68/72 = 94,4 % (87-98) | 23/24 = 95,8 % (80-99) | 66/72 = 91,7 % | 23/24 = 95,8 % |
| | weiß | 64/72 = 88,9 % (80-94) | 24/24 = 100 % (86-100) | 66/72 = 91,7 % | 21/24 = 87,5 % |
| | rot | 67/72 = 93,1 % (85-97) | 21/24 = 87,5 % (69-96) | 63/72 = 87,5 % | 23/24 = 95,8 % |
| | grün | 63/72 = 87,5 % (78-93) | 23/24 = 95,8 % (80-99) | 65/72 = 90,3 % | 22/24 = 91,7 % |
| | bunt | 69/72 = 95,8 % (88-99) | 18/24 = 75,0 % (55-88) | 63/72 = 87,5 % | 24/24 = 100 % |
| Flightgröße | schmal | 164/180 = 91,1 % (86-94) | 53/60 = 88,3 % (78-94) | 159/180 = 88,3 % | 57/60 = 95,0 % |
| | groß | 167/180 = 92,8 % (88-96) | 56/60 = 93,3 % (84-97) | 164/180 = 91,1 % | 56/60 = 93,3 % |
| Schaftlänge | kurz | 163/180 = 90,6 % (85-94) | 54/60 = 90,0 % (80-95) | 162/180 = 90,0 % | 58/60 = 96,7 % |
| | lang | 168/180 = 93,3 % (89-96) | 55/60 = 91,7 % (82-96) | 161/180 = 89,4 % | 55/60 = 91,7 % |
| Schaftfarbe | dunkel | 164/180 = 91,1 % (86-94) | 54/60 = 90,0 % (80-95) | 167/180 = 92,8 % | 57/60 = 95,0 % |
| | hell | 167/180 = 92,8 % (88-96) | 55/60 = 91,7 % (82-96) | 156/180 = 86,7 % | 56/60 = 93,3 % |
| Barreldicke | dünn | 164/180 = 91,1 % (86-94) | 55/60 = 91,7 % (82-96) | 163/180 = 90,6 % | 56/60 = 93,3 % |
| | dick | 167/180 = 92,8 % (88-96) | 54/60 = 90,0 % (80-95) | 160/180 = 88,9 % | 57/60 = 95,0 % |
| Barrelfarbe | dunkel | 172/180 = 95,6 % (91-98) | 56/60 = 93,3 % (84-97) | 168/180 = 93,3 % | 54/60 = 90,0 % |
| | hell | 159/180 = 88,3 % (83-92) | 53/60 = 88,3 % (78-94) | 155/180 = 86,1 % | 59/60 = 98,3 % |

Schwierig schneiden helle Barrel mit beiden Startwerten schlechter ab, wie echt nicht einheitlich. Für die übrigen Unterschiede reichen die Fallzahlen nicht.

### Falsche Treffer mit Status "sicher"

Startwert 1: 4 von 960, echt 0.

| Aufnahme | Soll, erkannt | Ursache |
|---|---|---|
| referenz-schwierig 007 Dart 3 | D7, 7 | eine schiefe Achse im Mittel |
| referenz-schwierig 119 Dart 2 | 5, 20 | angestoßener Dart |
| varianten-schwierig 036 Dart 3 | 9, 12 | eine schiefe Achse im Mittel |
| varianten-schwierig 055 Dart 1 | 0, D15 | eine schiefe Achse im Mittel |

Kontrollsatz: 9 von 960 (Referenz 4, Varianten 5, alle schwierig).

### Ursachen

Alle 70 falschen Würfe mit Startwert 1 angesehen, je einer Hauptursache zugeordnet (Urteil am Bild, die Grenzen zwischen den Verdeckungs- und Zerfallfällen sind unscharf). "Paar": Bei so vielen hätte der Schnitt zweier vorhandener Achsen das richtige Feld ergeben, ohne zu wissen, welches Paar.

| Ursache | Zahl | Paar | echte 14 | Stelle |
|---|---|---|---|---|
| Rand: Änderung erreicht die Scheibe kaum | 12 | 0 | 2 | Suchziele in `find_dart_axis` |
| Änderung zerfällt (wenig Kontrast) | 11 | 0 | 0 | `change_mask`, `MIN_LENGTH_PX` |
| Angestoßener Dart zählt zum neuen | 10 | 5 | 0 | `_without_stuck_darts`, `_dart_pixels` |
| Steckende Darts decken den Schaft, Flights dominieren | 10 | 0 | 4 | `change_mask`, `_belongs` |
| Eine schiefe Achse, `locate` mittelt oder wählt falsch | 9 | 8 | 2 | `locate` |
| Schnitt nah am Draht, Treffer höchstens 3,4 mm daneben | 9 | 3 | 1 | Achsanpassung in `find_dart_axis` |
| Flights statt Schaft (Blick längs auf den Dart) | 7 | 4 | 5 | `_dart_pixels`, `_toward_tip` |
| Nicht erkennbar: nur 1 Kamera sieht den Dart | 2 | 0 | 0 | |

- "Sieht den Dart": mindestens 30 mm von Spitze, Barrel und Schaft im Bild und nicht verdeckt. Keine zwei solchen Kameras unter mindestens 15° haben nur 4 der 960 Darts, 3 davon sind falsch (die 2 "nicht erkennbaren" und einer unter "Steckende Darts"). Die übrigen Fehler sind solche der Erkennung. Bei 7 falschen ist die Spitze in höchstens 1 Kamera frei (sichtbarer Anteil über 0,25), bei 5 davon sehen dennoch genug Kameras den Schaft.
- 2 der falschen Würfe (Rand, Zerfall) haben trotz zweier passender Achsen keinen Treffer (`locate`).
- Die Zuordnung der 14 echten Fehler ist unsicherer: Lage und Spitze sind dort unbekannt.
- `scene.py` ist an keinem Fehler beteiligt, `evaluate` prüft seine Schwellwerte nicht.
- Ohne Schatten neu gerendert wären 6 der 70 richtig. Ob echte Schatten ebenso stören, ist offen.

### Stand der Daten

Die Sätze lagen als `data/synth/<satz>-<teil>` und `data/synth/kontrolle/<satz>-<teil>` (je Startwert 9,6 GB) und sind seit 2026-12-31 gelöscht, siehe [Gemessene Sätze neu erzeugen](bedienung.md#gemessene-sätze-neu-erzeugen). Die Vergleichsläufe liegen weiter daneben als `baseline-<satz>-<teil>.json` (mit `report.py --compare`). Sie gelten für diese Quellen. Die Kalibrierung steht in den `meta.json`, der SHA-256 geht über Namen und Inhalt aller Dateien, gekürzt:

```sh
cd data/turns
find . -type f ! -name .DS_Store | LC_ALL=C sort | tr '\n' '\0' | xargs -0 shasum -a 256 | shasum -a 256 | cut -c1-16
```

| Ordner | Aufnahmen | Hash |
|---|---|---|
| `data/turns` | 65 | `756509dbfd41ca3a`, seit den [ergänzten Kameras](#achse-am-barrel-und-stahlspitze-2026-12-31) `ca0f7722c11a8a3e` |
| `data/turns-check` | 24 | `30f66ec6c9221d57` |
| `data/turns-check2` | 30 | `879e13d129449b7b` |

Neue Aufnahmen in `data/turns` ändern die wie echt verteilten Würfe: `live --turns <anderer Ordner>` nutzen, sonst lassen sich diese Sätze nicht gleich neu erzeugen.

## Schiefe Achsen (2026-12-30)

Widersprechen sich die drei Linien (eine liegt über 3 mm neben dem Schnittpunkt), zählt ein Paar, wenn sein Schnittpunkt im Mittel weniger als halb so weit von den eigenen Spitzenenden liegt wie der aller drei. "Sicher" verlangt jetzt 2 mm Abstand zur Feldgrenze zuzüglich des größten Linienabstands. Fast parallele Linien zählen bis 30 mm statt 20 mm zwischen den Spitzenenden. Gemessen an denselben Sätzen wie oben (Startwert 1), Kontrollsatz nicht ausgewertet.

| Würfe | vorher | nachher |
|---|---|---|
| Referenz schwierig | 334/360 | 336/360 |
| Varianten schwierig | 331/360 | 334/360 |
| Referenz wie echt | 116/120 | 116/120 |
| Varianten wie echt | 109/120 | 110/120 |
| Echt | 333/347 | 333/347 |
| Falsch mit "sicher", künstlich | 4 | 0 |
| Richtig mit "sicher", künstlich | 488 | 441 |
| Richtig mit "sicher", echt | 235 | 204 |

Von den 9 Fehlern mit der Ursache "schiefe Achse" sind 2 behoben. Bei den übrigen liegt kein Paar den Spitzenenden deutlich genug näher: schärfere Schwellen beheben weitere, machen aber echte Würfe falsch.

## Schaft statt Flights (2026-12-30)

Drei Änderungen an der Achsanpassung:

- Ein Fleck ohne länglichen Kern nimmt die Stücke des Schafts davor dazu, es gilt die Richtung mit den meisten Pixeln (bis 40 Grad neben der erwarteten, Lücke höchstens 150 px).
- Ruht die Anpassung auf weniger als 14 Scheibchen, zählt die Gerade, auf der die meisten schmalen liegen.
- Liegen die breiten Stellen vorn statt am Ende der Linie, wird ohne Flächen ab 41 px Durchmesser neu angepasst.

Gemessen an denselben Sätzen wie oben (Startwert 1), Kontrollsatz nicht ausgewertet.

| Würfe | vorher | nachher |
|---|---|---|
| Referenz schwierig | 336/360 | 346/360 |
| Varianten schwierig | 334/360 | 336/360 |
| Referenz wie echt | 116/120 | 117/120 |
| Varianten wie echt | 110/120 | 113/120 |
| Echt | 333/347 | 336/347 |
| Echt mit allen Kameras | 335/347 | 338/347 |
| Falsch mit "sicher", künstlich und echt | 0 | 0 |

Ungelöst bleibt der Blick längs auf den Dart: Von den 7 Fehlern "Flights statt Schaft" ist keiner behoben. Die Fälle mit Linie auf einem Flügel zu verwerfen, hätte echte Würfe falsch gemacht.

## Angestoßene Darts (2026-12-30)

Wird beim Wurf ein Zehntel der Pixel steckender Darts frei (dort sieht man wieder die leere Scheibe), hat der neue Dart einen bewegt. Dann entfällt auch, was sich bis 4 px neben den steckenden Darts verändert hat.

Gemessen an denselben Sätzen wie oben (Startwert 1), Kontrollsatz nicht ausgewertet.

| Würfe | vorher | nachher |
|---|---|---|
| Referenz schwierig | 346/360 | 345/360 |
| Varianten schwierig | 336/360 | 339/360 |
| Referenz wie echt | 117/120 | 117/120 |
| Varianten wie echt | 113/120 | 113/120 |
| angestoßen, stoßende Darts | 34/40 | 36/40 |
| Echt | 336/347 | 338/347 |
| Echt mit allen Kameras | 338/347 | 340/347 |
| Falsch mit "sicher", künstlich und echt | 0 | 0 |
| Richtig mit "sicher", künstlich | 457 | 454 |
| Richtig mit "sicher", echt | 212 | 213 |

Der Gewinn ist klein:

- Echt geben 3, 4 und 5 px sowie Anteil 0,08 bis 0,1 alle 338 richtige.
- Die schwierige künstliche Quote hängt an der Breite: Mit 3 oder 5 px statt 4 steigt sie nicht.
- Anteil 0,12 bis 0,15 gibt einen echten Treffer weniger, 0,05 macht 2 echte neu falsch.
- Echte Würfe mit leichtem Rauschen und `DIFF_THRESHOLD` 26 und 30 (10 Versuche): im Mittel 337,4 statt 335,4 richtig.

Die bewegte Lage selbst zu schätzen lohnt kaum: Selbst mit der bekannten Lage abgezogen sind nur 37/40 stoßende Darts richtig.

## Längs blickende Kamera (2026-12-30)

Aus zwei Linien und den Orten ihrer Kameras folgt die Dartachse im Raum. Schaut die dritte Kamera unter 20 Grad darauf und liegt ihre Linie über 3 mm neben dem Schnittpunkt des Paars, zählt das Paar, Status "knapp". Das gilt nur, wenn die Spitzenenden des Paars im Mittel höchstens 30 mm vom Schnittpunkt liegen, und ändert nur etwas, wenn sich das Feld ändert. Die Kameraorte sind aus der Kalibrierung geschätzt.

Gemessen an denselben Sätzen wie oben (Startwert 1), Kontrollsatz nicht ausgewertet.

| Würfe | vorher | nachher |
|---|---|---|
| Referenz schwierig | 345/360 | 349/360 |
| Varianten schwierig | 339/360 | 339/360 |
| Referenz wie echt | 117/120 | 117/120 |
| Varianten wie echt | 113/120 | 113/120 |
| geneigt | 114/120 | 117/120 |
| Draht | 116/120 | 117/120 |
| Echt | 338/347 | 338/347 |
| Echt mit allen Kameras | 340/347 | 340/347 |
| Falsch mit "sicher", künstlich und echt | 0 | 0 |
| Richtig mit "sicher", künstlich / echt | 454 / 213 | 454 / 213 |

- Alle 4 neu richtigen Würfe sind aus dem Referenzsatz.
- Grenzwinkel 20 bis 23 Grad gibt dasselbe, 15 bis 19 einen Wurf weniger, 25 und 30 machen 1 und 2 künstliche Würfe neu falsch.
- Echte Würfe mit leichtem Rauschen und `DIFF_THRESHOLD` 26, 28 und 30 (6 Versuche): kein Wurf ändert sein Feld zum Guten oder Schlechten.
- Ohne Rauschen mit `DIFF_THRESHOLD` 30 statt 28 wird ein echter Wurf durch die Regel falsch (turns-check 20261229-160407-010 Dart 1, T1 wird 1): Der Schnittpunkt des Paars liegt auf der Feldgrenze (0,02 mm). Bei 26 ändert die Regel nichts.

## Darts am Scheibenrand (2026-12-30)

Zwei Änderungen:

- Liegt in der Scheibe kein Fleck ab 120 px, darf der Dart im Bild 30 px statt 10 px neben ihr enden. Liegt dort einer, bleibt es bei 10 px.
- Zwei Linien ergeben keinen Treffer, wenn ihr Schnittpunkt höchstens 186 mm von der Mitte liegt und eine von ihnen erst weiter als 255,5 mm (Scheibenradius plus 30 mm) endet.

Gemessen an denselben Sätzen wie oben (Startwert 1), Kontrollsatz nicht ausgewertet. "Falsches Feld" und "kein Treffer" zählen alle 960 künstlichen Darts.

| Würfe | vorher | nachher |
|---|---|---|
| Referenz schwierig | 349/360 | 351/360 |
| Varianten schwierig | 339/360 | 341/360 |
| Referenz wie echt | 117/120 | 117/120 |
| Varianten wie echt | 113/120 | 113/120 |
| Rand | 113/120 | 117/120 |
| eng | 74/80 | 74/80 |
| verdeckt, angestoßen | je 36/40 | je 36/40 |
| geneigt, Draht | je 117/120 | je 117/120 |
| Echt | 338/347 | 338/347 |
| Echt mit allen Kameras | 340/347 | 340/347 |
| Falsches Feld, künstlich / echt | 20 / 7 | 20 / 7 |
| Kein Treffer, künstlich / echt | 22 / 2 | 18 / 2 |
| Falsch mit "sicher", künstlich und echt | 0 | 0 |
| Richtig mit "sicher", künstlich / echt | 454 / 213 | 464 / 213 |

- Alle 4 neu richtigen Würfe haben Soll 0 und hatten vorher keinen Treffer.
- Ohne die Regel für zwei Linien zeigen 3 weitere Darts ein falsches Feld statt keines Treffers. Allein ändert die Regel an diesen Sätzen nichts.
- Weite: 25 und 30 px geben dieselben richtigen Würfe, 25 px 2 weniger mit "sicher". 20 px gewinnt nur 2 der 4, ab 35 px wird ein Wurf neu falsch.
- Fleckgrenze: eng. 108 bis 121 px geben dasselbe Ergebnis, mit 107 oder 122 px ist ein Dart weniger richtig.
- Ende der Linie: 236 bis 256 mm verlieren keinen richtigen Wurf, unter 236 mm geht einer verloren, ab 257 mm kommt ein falsches Feld zurück. Der Wert liegt rund 1 mm unter dieser Kante, die an einem Fall abgelesen ist.
- Schnittpunkt: 176 bis 200 mm geben dasselbe.
- Ins Bild gemalte Bewegung 10 bis 40 px neben der Scheibe (Balken oder Fleck in 1 oder 3 Kameras) sowie Rauschen und `DIFF_THRESHOLD` 26 und 30: echt ändert sich kein Wurf. Bei den 145 künstlichen Darts mit Soll 0 samt den 4 neuen ging an diesen Störpositionen keiner verloren, je Versuch kamen 3 bis 4 dazu.
- An anderen Störpositionen wurden in 870 Versuchen 2 künstliche Randdarts verdrängt (referenz-schwierig 055 Dart 1, varianten-schwierig 053 Dart 1), gegen 4 bis 5 gewonnene je Versuch.
- Ohne neuen Dart erfindet `recognize` bei Bewegung neben der Scheibe in 2 oder 3 Kameras öfter einen Treffer als vorher: Balken in 3 Kameras 143 statt 49 von 330, Fleck in 3 Kameras 36 statt 1. Live ruft `Scene` die Erkennung erst ab 250 px Änderung in der Scheibe auf.

## Kontrastarme Darts (2026-12-30)

Kameras ohne Dartachse werden ein zweites Mal durchsucht, mit `DIFF_THRESHOLD` 20 statt 28. Ergibt das zusammen mit den vorhandenen Achsen einen Treffer, zählt er, Status "knapp". Sonst bleibt es beim ersten Ergebnis. `detect` und `tools/record.py` verfahren ebenso.

Gemessen an denselben Sätzen wie oben (Startwert 1), Kontrollsatz nicht ausgewertet. "Falsches Feld" und "kein Treffer" zählen alle 960 künstlichen oder 347 echten Darts.

| Würfe | vorher | nachher |
|---|---|---|
| Referenz schwierig | 351/360 | 354/360 |
| Varianten schwierig | 341/360 | 341/360 |
| Referenz wie echt | 117/120 | 117/120 |
| Varianten wie echt | 113/120 | 115/120 |
| eng | 74/80 | 75/80 |
| geneigt | 117/120 | 118/120 |
| verdeckt, angestoßen | je 36/40 | je 36/40 |
| Rand, Draht | je 117/120 | je 117/120 |
| Echt | 338/347 | 338/347 |
| Echt mit allen Kameras | 340/347 | 342/347 |
| Falsches Feld, künstlich / echt | 20 / 7 | 19 / 7 |
| Kein Treffer, künstlich / echt | 18 / 2 | 14 / 2 |
| Falsch mit "sicher", künstlich und echt | 0 | 0 |
| Richtig mit "sicher", künstlich / echt | 464 / 213 | 464 / 213 |

- 5 künstliche Würfe sind neu richtig, keiner neu falsch. Ein Wurf zeigt ein falsches Feld statt keines Treffers (varianten-wie-echt 036 Dart 1, D20 wird 0).
- Schwelle ohne Störung: 20, 23 und 24 machen keinen Wurf neu falsch, 21 und 22 einen echten, 12 bis 19 und 26 künstliche. 20 liegt also direkt neben Werten, bei denen ein echter Wurf falsch wird.
- Störungen (alle 1307 Darts, 7 Läufe: `DIFF_THRESHOLD` 26 und 30, 5-mal Rauschen; Summen gegen den Stand ohne zweite Suche mit derselben Störung):

| Schwelle der zweiten Suche | 20 | 23 |
|---|---|---|
| Neu richtig, künstlich / echt | 39 / 1 | 33 / 1 |
| Neu falsch, künstlich / echt | 1 / 1 | 0 / 1 |
| Falsches Feld statt kein Treffer | 5 | 3 |

- 20 gewinnt mehr, 23 macht weniger falsch. Es bleibt bei 20.
- "eng" 75/80 ist nicht robust: ohne Störung hängt es an einem Wurf und gilt von 18 bis 23, unter den 7 Störungen sind es im Mittel 74,1 und unter Rauschen in keinem der 5 Läufe 75. "Varianten wie echt" ab 114 hält in 6 von 7.
- Ohne neuen Dart erfindet `recognize` bei blasser Bewegung neben der Scheibe (Kontrast 22 bis 27) Treffer, die es ohne zweite Suche nicht gab: bis zu 17 von 347 Versuchen (Balken in 3 Kameras, Klotz 14). Live löst das in diesen Versuchen nicht aus, weil in der Scheibe keine 250 px Änderung entstehen.
- Rechenzeit je Dart mit zweiter Suche (CPU, ohne die 0,3 s Ruhe): im Median 0,19 s, höchstens 0,37 s. Mit Ruhe also höchstens etwa 0,67 s.

## Abnahme (2026-12-31)

"Vorher" ist die Ausgangsquote vor allen Änderungen an der Erkennung, "heute" der Stand nach dem letzten Abschnitt. Beide mit `evaluate` bzw. `report.py` an denselben Aufnahmen. Der Kontrollsatz wurde für die Abnahme einmal gemessen, keine Einstellung wurde an ihm vorgenommen.

| Würfe | Startwert 1 vorher | heute | Ziel | Kontrollsatz vorher | heute |
|---|---|---|---|---|---|
| Referenz schwierig | 334/360 | 354/360 | gestiegen | 340/360 | 345/360 |
| Varianten schwierig | 331/360 | 341/360 | gestiegen | 323/360 | 337/360 |
| Referenz wie echt | 116/120 | 117/120 | mindestens 114 | 117/120 | 118/120 |
| Varianten wie echt | 109/120 | 115/120 | mindestens 114 | 113/120 | 117/120 |
| alle künstlichen | 890/960 | 927/960 | | 893/960 | 917/960 |
| Falsch mit "sicher" | 4 | 0 | 0 | 9 | 3 |

Je Problemfall, nur die Darts, die den Fall ausmachen, beide Sätze zusammen:

| Fall | Startwert 1 vorher | heute | Ziel | Kontrollsatz vorher | heute |
|---|---|---|---|---|---|
| eng | 69/80 | 75/80 | 75 | 72/80 | 74/80 |
| verdeckt | 34/40 | 36/40 | 35 | 36/40 | 37/40 |
| Rand | 111/120 | 117/120 | 117 | 108/120 | 112/120 |
| Draht | 114/120 | 117/120 | nicht sinken | 115/120 | 118/120 |
| geneigt | 113/120 | 118/120 | 116 | 115/120 | 119/120 |
| angestoßen | 30/40 | 36/40 | 34 | 30/40 | 29/40 |

| Echte Würfe | vorher | heute | Falsch mit "sicher" |
|---|---|---|---|
| `data/turns` | 183/191 | 184/191 | 0 |
| `data/turns-check` | 68/70 | 69/70 | 0 |
| `data/turns-check2` | 82/86 | 85/86 | 0 |
| gesamt | 333/347 | 338/347 | 0 |

Kein echter Wurf ist neu falsch.

### Einordnung

- Mit Startwert 1 sind alle Ziele erreicht. An diesen Sätzen wurde entwickelt.
- Auf dem Kontrollsatz ist der Gewinn kleiner: 24 Darts mehr richtig statt 37, die Fehler sinken von 67 auf 43 statt von 70 auf 33. 6 Darts sind dort neu falsch (Startwert 1: 3).
- "angestoßen" liegt auf dem Kontrollsatz 1 unter seinem Startwert. Die Vorgabe "je Fall nicht darunter" ist damit verfehlt.
- An den Zielwerten gemessen lägen dort eng, Rand und angestoßen darunter.
- 3 falsche Treffer mit "sicher" bleiben: referenz-schwierig 109 Dart 2 (17 als 2), varianten-schwierig 105 Dart 3 (14 als D14) und 117 Dart 2 (D2 als 0).
- Die Gegenprobe mit neuen echten Würfen ([Messen](#messen)) steht aus.

### Live zu prüfen

Die gespeicherten Aufnahmen und künstlichen Bilder decken das nicht ab, mit Kameras und Scheibe von Hand testen:

- Darts in den Zahlenring werfen.
- Neben der Scheibe bewegen, auch beim Ziehen der Darts: Erscheinen erfundene Treffer?
- Einen steckenden Dart mit dem nächsten anstoßen.
- Kontrastarme Darts werfen.
- Darauf achten, ob der häufigere Status "knapp" stört.
- `uv run python tools/record.py` kurz probieren.

## Falsch gelesene Würfe (2026-12-31)

Drei Änderungen an 8 Fehlwürfen (`tests/fixtures/real-*`), 7 sind behoben:

- Schmale Stellen hinter Barrel und Schaft entfallen, wenn sie neben der Linie davor liegen.
- Verdecken steckende Darts den Schaft, zählen auch die Stücke davor.
- Hat sich nur ein steckender Dart bewegt, gibt es keinen Treffer.

Echte Würfe mit `evaluate`, die künstlichen Sätze sind nicht neu gemessen. Die Zahlen rechnen noch mit den damals gespeicherten Kameras, berichtigt im [nächsten Abschnitt](#achse-am-barrel-und-stahlspitze-2026-12-31): Der neu falsche D20-Wurf war kein Fehler der Erkennung, `real-beside-stuck-3` ist inzwischen richtig.

| Würfe | vorher | nachher |
|---|---|---|
| `data/turns` | 184/191 | 185/191 |
| `data/turns-check` | 69/70 | 69/70 |
| `data/turns-check2` | 85/86 | 86/86 |
| gesamt | 338/347 | 340/347 |
| Falsches Feld / kein Treffer | 7 / 2 | 5 / 2 |
| Falsch mit "sicher" | 0 | 0 |
| Richtig mit "sicher" | 213 | 224 |

- Neu richtig sind 3 Würfe, neu falsch ist 1: `turns` 20261229-151749-012 Dart 3, D20 wird 20, 0,5 mm neben dem Draht.
- Offen bleibt `real-beside-stuck-3`: Die Linie in cam3 liegt etwa 6 px schief, auch ohne cam2 ergibt sich T13 statt 13.

Grenzen der neuen Schwellwerte, alle an denselben Würfen gewählt, unabhängige Daten gibt es nicht:

- Achsanpassung (`SHAFT_POSITION`, `MAX_REAR_OFFSET_PX`, `MIN_FRONT_SLICES`): Einzeln um ±20 % verändert bleiben mindestens 338 echte Würfe richtig. Alle drei zusammen (45 Kombinationen, `SHAFT_POSITION` 0,57 bis 0,69, die anderen etwa ±20 %) geben 337 bis 340. Am empfindlichsten ist `SHAFT_POSITION`: ab 0,66 liegt das Ergebnis unter dem ohne diese Änderung (339), bei 0,504 kippt `real-tip-4`.
- Achsanpassung, 23 Vergleiche, 22 davon gestört (andere Konstanten, Verschiebung, Helligkeit, Rauschen, JPEG, Unschärfe): 18-mal besser als ohne die Änderung, 4-mal gleich, 1-mal schlechter.
- Verdeckter Schaft: Mit 36 statt 30 px (`MAX_SHAFT_WIDTH_PX`, nur an dieser Stelle) geht ein neu richtiger Wurf verloren.
- Bewegter Dart: Gerückte Darts wachsen um etwa 1,0, echte neue mindestens um 2,07, die Grenze ist 1,4. Verschiebt der neue Dart steckende sehr weit oder wirft sie heraus, kann er unerkannt bleiben (nur künstlich ausgelöst).

Zeit je Dart, 60 echte Darts (darunter die 15 langsamsten), ein Prozess, je 3 Messungen abwechselnd alt und neu, Last 5 bis 13 auf 16 Kernen. Die Grenze von 1 s gilt dem Ergebnis, also Rechnen plus 0,3 s Ruhe, wie `evaluate` es ausgibt.

| Rechnen | vorher | nachher |
|---|---|---|
| Median | 0,18 s | 0,21 s |
| langsamster Dart | 0,38 s | 0,41 s |

Mit Ruhe braucht der langsamste Dart 0,71 s, die langsamste Einzelmessung nachher 0,90 s.

## Achse am Barrel und Stahlspitze (2026-12-31)

### Berichtigte Aufnahmen

17 Darts in `data/turns` (2026-12-29, 15:11 bis 15:34) nannten nur 2 Kameras in `changed`: gespeichert, bevor alle nicht verrutschten Kameras ausgewertet wurden. `evaluate` rechnete sie deshalb anders als `live` heute. Die fehlende Kamera ist in den `meta.json` ergänzt (keine war verrutscht, 0,0 px), Bilder und bestätigte Felder sind unverändert. D20 in `20261229-151749-012` Dart 3 war damit ein Datenfehler: Die ergänzte cam3 zeigt die Spitze.

Alle drei Stände an den berichtigten Aufnahmen; `a492bfb` ist der Stand vor, `de1c934` der nach den Änderungen an [falsch gelesenen Würfen](#falsch-gelesene-würfe-2026-12-31).

| Würfe | `a492bfb` | `de1c934` | heute |
|---|---|---|---|
| `data/turns` | 188/191 | 190/191 | 190/191 |
| `data/turns-check` | 69/70 | 69/70 | 69/70 |
| `data/turns-check2` | 85/86 | 86/86 | 86/86 |
| gesamt | 342/347 | 345/347 | 345/347 |
| Falsches Feld / kein Treffer | 4 / 1 | 2 / 0 | 2 / 0 |
| Falsch mit "sicher" | 0 | 0 | 0 |
| Richtig mit "sicher" | 216 | 228 | 228 |

Offen sind `turns` 20261229-152512-030 Dart 3 (0 als 5) und `turns-check` 20261229-160904-022 Dart 2 (T15 als 15).

### Achsen (A)

`real-beside-stuck-3` zählte als T13 statt 13. Zwei der drei Achsen waren falsch, beide Korrekturen sind nötig:

- cam2: Der schräge Flügelrand war größer als die Barrel-Stücke. Liegen mindestens 2 Stücke in Dartrichtung davor, folgt die Achse ihnen. Abstand zur sichtbaren Spitze 0,43 statt 30,2 mm.
- cam3: Flights drehten die Linie hinter einem kurzen Schaft. Reichen die Scheibchen vorn nicht für den Vergleich, enden Schaft und Barrel an der ersten breiten Stelle, sofern das Stück davor 40 px lang ist.

Alle 8 `real-*` sind richtig. An den 347 echten Würfen ändert sich gegenüber `de1c934` weder Feld noch Status, die künstlichen Sätze sind nicht neu gemessen.

Grenzen:

- Die Wirkung ist nur an `real-beside-stuck-3` belegt, neue unabhängige Würfe gibt es nicht. Alle Schwellwerte sind an den gemessenen Würfen gewählt.
- Der Fix hat keine Reserve: Er entfällt mit 11 statt 10 Scheibchen Mindestlänge, `MIN_FRONT_SLICES` 10 oder `MIN_BARREL_PIECES` 3. Unter gestörten Bildern ist der Wurf in 33 von 40 Läufen richtig (vorher 4).
- ±10 und ±20 % halten die echten Quoten. `MIN_ALIGNMENT` wurde dabei in Grad variiert (16 bis 24); 20 % auf den Kosinus (41 Grad) geben in `turns-check2` 85/86.
- Verworfen: bei jeder Schaftlänge an der ersten breiten Stelle enden. Ohne Störung `turns` 191/191, bei Verschiebung unter 1 px gehen aber Würfe verloren.
- Unter einer Verschiebung wird `turns-check2` 20261229-164000-009 Dart 3 als 18 "sicher" gelesen statt D18, schon vor diesen Änderungen.

### Stahlspitze (B), verworfen

Die Achse endet meist vor der Spitze (1010 Achsen: im Median 7,7 mm vor dem Treffer). Am Draht sollte deshalb die in Verlängerung der Achse gesehene Stahlspitze entscheiden, höchstens mit "knapp".

Die Suche fand an richtig erkannten Würfen 41 % der Spitzen, im Median 2,3 mm neben dem Treffer (90 %: 5,6 mm). Höchstens 2 mm neben dem Draht nannte sie in 43 von 52 Fällen das richtige Feld. In cam2 von `real-beside-stuck-3` lag sie mit von Hand gesetzter Achse 1,8 mm neben der abgelesenen Spitze.

Gemessen mit Spitze bis 2 mm neben dem Draht und bis 3 mm neben dem Schnittpunkt der Achsen:

| Würfe | nur A | A und B |
|---|---|---|
| `data/turns` | 190/191 | 187/191 |
| `data/turns-check` | 69/70 | 70/70 |
| `data/turns-check2` | 86/86 | 86/86 |
| `real-*` | 8/8 | 8/8 |
| 20 Verschiebungen unter 1 px | 6814/7100 | 6770/7100 |
| Helligkeit, Rauschen, JPEG, Unschärfe (je 710) | 698, 698, 701, 703 | 691, 694, 697, 698 |
| `real-beside-stuck-3` gestört | 33/40 | 33/40 |

Das Ende der Spur ist oft nicht der Einstich. Fünf andere Grenzwerte waren ebenfalls schlechter; nur zu zählen, wenn zwei Kameras dasselbe Feld sehen, schadet nicht und bringt nichts. Der Code ist entfernt.

### Zeit je Dart

347 echte Darts, je 3 Messungen abwechselnd `de1c934` und heute, Last 2 bis 6 auf 16 Kernen.

| Rechnen | `de1c934` | heute |
|---|---|---|
| Median | 0,16 s | 0,16 s |
| langsamster Dart | 0,31 s | 0,31 s |

Mit 0,3 s Ruhe braucht der langsamste Dart 0,61 s, die langsamste Einzelmessung heute 0,86 s.

## 3D-Dart als zweite Messung (2027-01-01)

`vision/dart_fit.py` passt einen 3D-Dart mit allgemeinen Maßen (`GENERIC_SHAPE`) an alle Kamerabilder an. Die Suche beginnt an den Achsen der Regeln und an einem groben Raster über die ganze Scheibe. **Die Erkennung nutzt ihn noch nicht**, Feld und Status sind unverändert (190/191, 69/70, 86/86).

### Treffer

"Einig" und "uneinig": 3D-Dart gegen die Regeln von heute, je Feld. "Nur 3D": Regeln ohne Treffer.

| Würfe | n | Regeln richtig | 3D richtig, ohne Schwelle | einig | davon falsch | uneinig (Regeln / 3D richtig) | Enthaltung | nur 3D (richtig) |
|---|---|---|---|---|---|---|---|---|
| echt | 347 | 345 | 343 | 338 | 0 | 4 (2 / 1) | 5 (1,4 %) | 0 |
| echt, Nachher-Bild unter 1 px verschoben | 347 | 341 | 342 | 334 | 0 | 9 (4 / 5) | 3 | 1 (1) |
| echt, alle Bilder einer Kamera gleich verschoben | 347 | 342 | 339 | 332 | 0 | 10 (6 / 3) | 4 | 1 (1) |
| `varianten`, Startwert 1 | 480 | 456 | 452 | 437 | 4 (0,8 %) | 27 (18 / 9) | 9 (1,9 %) | 7 (6) |
| `varianten`, Startwert 3 | 480 | 461 | 460 | 443 | 2 (0,4 %) | 24 (14 / 9) | 12 (2,5 %) | 1 (1) |

- Mit Schwelle (Enthaltung zählt nicht als richtig) liest der 3D-Dart 339 echte, 448 (Startwert 1) und 451 (Startwert 3) Würfe richtig.
- "Einig, aber falsch" bezogen auf alle Würfe; nur auf die einigen bezogen 0,9 % (Startwert 1) und 0,5 % (Startwert 3). Im Teil `schwierig` von Startwert 1 liegt er über 1 %: 4 von 360 (1,1 %, auf die einigen 1,2 %). Startwert 3 `schwierig` 2 von 360, beide `wie-echt` 0.
- Die 2 echten Fehler der Regeln sind beide als uneinig gemeldet. Künstlich: 9 von 13 (Startwert 1) und 10 von 12 (Startwert 3).
- `real-*` ohne `real-moved-only-1`: 6 von 7 richtig, keiner im damals falschen Feld. Bei `real-tip-2` liest er D16 statt D7, die Regeln richtig. `synth-*` alle einig und richtig.

### Suche ab den Achsen gegen freie Suche

Frei heißt: nur das Raster, ohne die Achsen der Regeln.

| Würfe | Suche | 3D richtig, ohne Schwelle | einig | davon falsch | uneinig |
|---|---|---|---|---|---|
| echt | mit Achsen | 343 | 338 | 0 | 4 |
| echt | frei | 333 | 328 | 0 | 15 |
| Startwert 1 | mit Achsen | 452 | 437 | 4 | 27 |
| Startwert 1 | frei | 436 | 420 | 3 | 44 |
| Startwert 3 | mit Achsen | 460 | 443 | 2 | 24 |
| Startwert 3 | frei | 438 | 424 | 3 | 42 |

Ohne Schwelle nennen beide Suchen bei 335 von 347 echten Würfen dasselbe Feld. Mit Achsen ist die zweite Messung nicht ganz unabhängig, falsche Übereinstimmungen werden dadurch nicht messbar häufiger, unnötige Widersprüche seltener.

### Schwelle

`MIN_SCORE = 0.35`, gewählt nur an Startwert 1: Bis dahin gehen höchstens 1 % der Übereinstimmungen verloren (437 von 441), bei 0,40 schon 12, ohne dass nennenswert weniger falsche übrig bleiben (3 statt 4). Die Schwelle fängt vor allem Änderungen ab, die kein Dart erklärt (gezeichnete Scheibe statt Dart: 0,31).

### Zeit je Dart

Mac (M4 Max, 16 Kerne, Last 3 bis 14), 347 echte Darts, ein Prozess:

| | Median | langsamster Dart |
|---|---|---|
| Regeln | 0,16 s | 0,32 s |
| 3D-Dart | 0,13 s | 0,15 s |
| Summe mit 0,3 s Ruhe | 0,59 s | 0,74 s |

- Der 3D-Dart rechnet die Änderung nur noch im Ausschnitt um die Unterschiede und das Raster mit `cv2.remap`: an 58 Darts abwechselnd gemessen 0,13 statt 0,16 s, langsamster 0,14 statt 0,16 s. Von 347 Feldern änderte sich dadurch keins.
- "Nur bei knapp" senkt die Zeit des langsamsten Darts nicht: er ist selbst "knapp".
- **Windows-Rechner: noch nicht gemessen** (`tools/measure_time.py`). Unter 1 s bleibt nur, wenn er höchstens etwa 1,6-mal so lange rechnet wie der Mac.

### Abbruchgrenzen

| Prüfung | Grenze | Gemessen |
|---|---|---|
| Langsamster Dart samt Ruhe, Windows-Rechner | unter 1 s, notfalls nur bei "knapp" | offen, Mac 0,74 s |
| 347 echte Würfe: einig, aber falsch | höchstens 1 | 0 |
| 347 echte Würfe: uneinig | höchstens 35 | 4 |
| 7 `real-*`: nicht dasselbe falsche Feld wie damals | mindestens 6 | 7 |
| Künstliche Würfe mit anderen Darts: einig, aber falsch | höchstens 1 % | 0,8 % und 0,4 % (Startwert 1, nur `schwierig`: 1,1 %) |
| Echte Würfe unter 1 px verschoben: einig, aber falsch | höchstens 1 % | 0 %, mit anderen Zufallsverschiebungen bis 0,3 % (1 von 333) |

Empfehlung: bei jedem Dart rechnen, vorbehaltlich der Messung am Windows-Rechner.

### Grenzen der Aussage

- Die meisten Felder der echten Würfe hat der Nutzer nur bestätigt, nicht korrigiert. Das begünstigt die Regeln.
- `GENERIC_SHAPE` liegt nah am meist geworfenen Dart. Die künstlichen "anderen Darts" ändern nur Flightgröße, Schaftlänge, Barreldicke und Farben, Spitze und Barrellänge (50 mm) passen zum Modell. Deutlich andere Darts sind ungeprüft.
- Die künstlichen Bilder sind mit demselben Kameramodell (`vision/camera.py`) und exakter Kalibrierung gerendert, mit dem angepasst wird. Das begünstigt den 3D-Dart.
- Startwert 3 war vorher unbenutzt. Sätze: `generate varianten` mit 120 `schwierig` und 40 `wie-echt` unter `data/synth/dartfit-<Startwert>/`.

## Weitere Darts in einer Änderung (2027-01-02)

`fit_darts` blendet den gefundenen Dart samt Rand aus und sucht im Rest erneut, solange mindestens 2 Kameras noch 250 px Änderung haben. Ein weiterer Dart braucht eine Deckung ab 0,43 (`MIN_FURTHER_SCORE`), der erste wie bisher ab 0,35, sonst gibt es keinen. **Die Erkennung nutzt es noch nicht.**

Echte Würfe vom 2026-12-29 ("alt") und 2027-01-01 ("neu"), höchstens 3 Darts je Ereignis. "Zusammen": Bei "sicher" gilt für den ersten Dart das Feld der Regeln, bei "knapp" das des 3D-Darts, weitere kommen aus der Suche.

| Würfe | Darts | Regeln | zusammen | erfundene Darts |
|---|---|---|---|---|
| alt, einzeln | 347 | 345 | 345 | 3 (in 2 Ereignissen) |
| neu, einzeln | 84 | 67 | 78 | 0 |
| neu, 15 Doppelwürfe | 30 | 8 | 23 | |
| künstlich, 80 Doppelwürfe | 160 | 66 | 137 | 3 |
| künstlich, einzeln | 120 | 117 | 118 | 0 |

- Doppelwürfe: in 13 von 15 ein zweiter Dart, 10 ganz richtig.
- 3 Ereignisse ohne Dart zählen oben nicht. In einem davon findet die Suche 2 Darts im Feld 0.
- Die Schwelle 0,43 ist an den neuen Würfen abgelesen.
- Ein erfundener Dart kann besser decken als der echte (0,71 gegen 0,61). Der erste in der Liste ist daher nicht immer der, den die Regeln sehen.
- Die künstlichen Doppelwürfe dienten nie zum Einstellen: `generate varianten wie-echt --count 40 --seed 7`, je Aufnahme Dart 1 und 2 sowie 2 und 3 als ein Ereignis. Einzeln: jeder Dart für sich.
- `fit_dart` liefert an 450 echten Würfen dieselben Ergebnisse wie vorher.

Zeit am Mac (M4 Max, ein Prozess, 450 echte Darts mit `tools/measure_time.py`). Andere Läufe lasteten den Rechner stark aus (Last 48 vorher, 17 nachher, 16 Kerne), die Werte sind daher eher zu hoch. "Zusätzlich" ist, was `fit_darts` länger rechnet als `fit_dart`.

| Ereignisse | 3D-Dart, Median / max. | zusätzlich, Median / max. | Summe mit 0,3 s Ruhe, Median / max. |
|---|---|---|---|
| 435 ohne Doppelwurf | 0,13 / 0,39 s | 0,01 / 0,22 s | 0,62 / 1,26 s |
| 15 Doppelwürfe | 0,14 / 0,26 s | 0,05 / 0,15 s | 0,64 / 1,03 s |
