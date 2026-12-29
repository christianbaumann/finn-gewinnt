# finn-gewinnt

Darterkennung für eine Steeldart-Scheibe mit 3 USB-Kameras, ohne KI. Stand: Kalibrierung, Live-Anzeige, Korrektur und Speichern der Aufnahmen im Browser, Kamerazuordnung beim Start, Warnung bei verrutschter Kamera, Messung der Trefferquote. Das Ziel von 95 % richtigen Feldern ist noch nicht erreicht (siehe unten).

Konzept: [docs/brainstorm/index.html](docs/brainstorm/index.html)

## Einrichtung

Voraussetzung: [uv](https://docs.astral.sh/uv/), 3 USB-Kameras mit 1280x720.

```sh
uv sync
```

macOS fragt beim ersten Zugriff nach der Kamerafreigabe für das Terminal. Nachträglich: Systemeinstellungen > Datenschutz & Sicherheit > Kamera.

## Befehle

```sh
uv run finn-gewinnt cameras                    # Kameras mit unique ID auflisten
uv run finn-gewinnt web                        # Kalibrierung auf http://127.0.0.1:8000
uv run finn-gewinnt live                       # Aufnahme live auf http://127.0.0.1:8000
uv run finn-gewinnt measure --seconds 30       # Bildrate, Aussetzer, Zeitversatz
uv run finn-gewinnt snapshot --label empty     # Bildsatz nach data/<Zeit>/
uv run finn-gewinnt snapshot --label darts --out data/<Zeit>
uv run finn-gewinnt detect <Ordner>            # neuen Dart im Bildpaar erkennen
uv run finn-gewinnt evaluate                   # Trefferquote der geprüften Aufnahmen
```

`measure` und `snapshot` nehmen die USB-Kameras. Andere Auswahl: `--cameras ID ID ID`.

`measure` endet mit Fehlercode, wenn eine Kamera unter 25 fps liefert oder länger als 1 s ausfällt.

Kameras werden nur über die unique ID angesprochen, da der Index wechseln kann. `cam1` bis `cam3` folgen den sortierten IDs oder der Reihenfolge von `--cameras`. Unter macOS hängt die ID der USB-Kameras am Anschluss, `live` erkennt die Kameras daher am Bild (siehe unten).

`data/` enthält Bilder, Kalibrierung und gespeicherte Aufnahmen und ist nicht in Git.

`detect` vergleicht `<Kamera>-empty.png` mit `<Kamera>-darts.png` (`--before`, `--after`), nennt Feld, Punkte und Sicherheit und legt die Achsen als Kontrollbilder in `data/detect/` ab. Die Kalibrierung kommt aus der `meta.json` des Ordners, sonst `--calibration data/calibration`; `snapshot` speichert sie nicht mit.

## Kalibrieren

1. `uv run finn-gewinnt web` starten, die Scheibe muss leer sein.
2. 3 Kameras wählen, "Bilder aufnehmen".
3. Je Kamera am äußeren Rand des Triple-Rings die Drähte 20/1, 6/10, 3/19 und 11/14 anklicken.
   Wurde schon einmal gespeichert, markieren große Kreise und ein Pfeil die ungefähren Stellen, auch nach dem Umstecken.
4. Grenzen und Zahlen prüfen, ein Klick ins Bild zeigt Feld und Punkte. Um eine gerade Zahl Felder gedrehte Klicks (z. B. Beginn bei 3/19) erkennt nur das Auge an den Zahlen.
5. "Speichern" legt Kalibrierung und zugeschnittene Referenzbilder in `data/calibration/` ab.

Ohne Kameras: `uv run finn-gewinnt web --replay tests/fixtures/throw-01`.

Die Ringradien in `domain/board.py` sind an einer Winmau Blade 6 gemessen (Drahtmitte). Andere Scheiben vorher prüfen.

## Spielen

1. Kalibrieren, `web` beenden (beide brauchen die Kameras).
2. Scheibe leeren, `uv run finn-gewinnt live` starten, Seite öffnen.
3. Darts werfen. Die Seite zeigt Feld, Punkte, Summe und je Kamera die Dartachse.
4. Ergebnis prüfen, korrigieren und "Aufnahme bestätigen". Beides geht nur vor dem Ziehen der Darts.
5. Darts ziehen: die nächste Aufnahme beginnt von selbst. Klappt das nicht, "Nächste Aufnahme" drücken.

"unklar" heißt, die Position ließ sich nicht bestimmen, der Dart zählt 0.

### Neustart und verrutschte Kamera

- Beim Start ordnet `live` die Kameras anhand der Kalibrierbilder zu, auch nach dem Umstecken. Die Scheibe muss leer sein. Die neuen IDs landen in `data/calibration/meta.json`.
- Ist die Zuordnung nicht eindeutig, zeigt der Browser Kalibrierbilder und aktuelle Bilder zur Auswahl.
- Bei ruhiger Szene prüft `live` die Lage der Drähte und Zahlen. Ab 3 px Verschiebung erscheint eine Warnung, die Kamera zählt nicht mit (Treffer höchstens "knapp").
- Verdeckt etwas die Scheibe, wartet die Auswertung. Bleibt das 5 s so, gilt die Kamera als verrutscht. Mit weniger als 2 Kameras wird nichts erkannt.
- Der Link in der Warnung kalibriert nur diese Kamera neu: Darts ziehen, "Bilder aufnehmen", 4 Klicks, "Speichern". Danach beginnt eine neue Aufnahme.

### Korrigieren

- Falscher Treffer: in der Liste oder seinen Punkt auf der Scheibe anklicken, dann die richtige Stelle auf der Scheibe. Außerhalb des Double-Rings zählt 0.
- Fehlender Treffer: ohne Auswahl auf die Scheibe klicken.
- "Abpraller (0)" ergänzt einen Dart mit 0 oder setzt den ausgewählten auf 0.
- "Treffer löschen" entfernt den ausgewählten.

### Gespeicherte Aufnahmen

Nur bestätigte Aufnahmen landen in `data/turns/<Zeit>-<Aufnahme>/` (anderer Ort: `--turns`): die leere Scheibe (`empty1`), je Dart die Bilder davor (`dartN-before`) und danach (`dartN-after`), in `meta.json` das erkannte (`recognized`) und bestätigte (`confirmed`) Ergebnis samt Kalibrierung. Die Bilder sind vollständig (1280x720), der Hintergrund samt Personen ist darauf. Eine Aufnahme braucht ca. 24 MB. Eine spätere Änderung setzt `verified` auf `false`, bis erneut bestätigt wird.

## Genauigkeit messen

Ziel: mindestens 95 % richtige Felder bei 100 Würfen, Ergebnis unter 1 s je Dart.

1. Mit `uv run finn-gewinnt live` spielen, bei verschiedenem Tageslicht. Jede Aufnahme vor dem Ziehen korrigieren und bestätigen: übersehene Darts ergänzen, falsche Treffer anklicken und richtig setzen.
2. `uv run finn-gewinnt evaluate` erkennt alle bestätigten Aufnahmen aus den gespeicherten Bildern neu (anderer Ort: `--turns`).
3. Nach Änderungen an der Erkennung mit 100 neuen Würfen in eigenem Ordner gegenprüfen, je Prüfung ein neuer Ordner: `live --turns data/turns-check3`, dann `evaluate --turns data/turns-check3`.

Ausgegeben werden Quote, Zeit bis zum Ergebnis, Fehler nach Status, Kamerazahl und Abstand zur Feldgrenze sowie die Fehlerliste. `unklar` und übersehene Darts zählen als falsch. Ergänzte Abpraller und gelöschte Treffer zählen nicht als Wurf; ein erkannter Dart, der auf "Abpraller" gesetzt wird, zählt als falsch. Nach dem Bestätigen geänderte, nicht erneut bestätigte Aufnahmen fehlen in der Quote, ihre Anzahl wird ausgegeben. Unter 95 % endet der Befehl mit Fehlercode.

### Ergebnis 2026-12-29

175 von 191 Würfen richtig (91,6 %), Ergebnis nach höchstens 0,50 s. Winmau Blade 6, 3 Kameras mit 1280x720.

| Kameras mit Dartachse | Falsch |
|---|---|
| 3 | 1 von 148 |
| 2 oder keine | 15 von 43 |

Hauptursachen:

- Die dritte Kamera fällt aus: Ragt ein Dart in ihrem Bild über die Scheibe hinaus, liegt innerhalb der Scheibe zu wenig Änderung.
- Die verbleibenden zwei Linien sind fast parallel oder eine ist falsch, weil Flights den Schaft verdecken.
- 5 Fehler sind Darts neben dem Double-Ring.

Danach in drei Runden verbessert: alle Kameras auswerten; Darts neben der Wertung und knapp neben der Scheibe suchen; angestoßene steckende Darts ausblenden. "Beim Werfen" ist das Ergebnis mit neuen Würfen, "heute" dieselben Bilder mit dem aktuellen Stand und allen Kameras:

| Würfe | Beim Werfen | Heute |
|---|---|---|
| 191 (erste Messung) | 175 (91,6 %) | 184 |
| 70 | 64 (91,4 %) | 67 |
| 86 | 76 (88,4 %) | 82 |
| 347 gesamt | 315 (90,8 %) | 333 (96,0 %) |

Alle diese Würfe dienten zum Nachbessern, die Gegenprobe mit neuen steht aus. `evaluate` zeigt für die erste Messung 181, weil diese Aufnahmen nur die damals ausgewerteten Kameras nennen.

## Testwürfe aufnehmen

Nach dem Kalibrieren:

```sh
uv run python tools/record.py
```

Führt durch 12 Würfe, meldet je Wurf das erkannte Feld und legt die Bildpaare unter `tests/fixtures/dart-NN/` ab. Wohin die Darts gehören, zeigt [docs/testwuerfe/index.html](docs/testwuerfe/index.html), das Skript öffnet die Seite selbst.

## Entwicklung

```sh
uv run playwright install chromium   # einmalig, sonst wird der Browsertest übersprungen
uv run pytest
uv run ruff check
uv run ruff format --check
```
