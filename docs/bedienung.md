# Bedienung

## Kalibrieren

- Klickpunkte: die Drähte 20/1, 6/10, 3/19 und 11/14 am äußeren Rand des Triple-Rings.
- Nach dem ersten Speichern markieren große Kreise und ein Pfeil die ungefähren Stellen, auch nach dem Umstecken.
- Ein Klick ins Bild zeigt Feld und Punkte. Um eine gerade Zahl Felder gedrehte Klicks (z. B. Beginn bei 3/19) erkennt nur das Auge an den Zahlen.
- Ablage: `data/calibration/` (Kalibrierung und zugeschnittene Referenzbilder).
- Ohne Kameras: `uv run finn-gewinnt web --replay tests/fixtures/throw-01`.
- Die Ringradien in `domain/board.py` sind an einer Winmau Blade 6 gemessen (Drahtmitte). Andere Scheiben vorher prüfen.

## Spielen

- `web` vorher beenden, beide brauchen die Kameras. Beim Start von `live` muss die Scheibe leer sein.
- Korrigieren und Bestätigen gehen nur vor dem Ziehen der Darts.
- Nach dem Ziehen beginnt die nächste Aufnahme von selbst, sonst "Nächste Aufnahme" drücken.
- "unklar": Position nicht bestimmbar, der Dart zählt 0.

### Korrigieren

- Falscher Treffer: in der Liste oder seinen Punkt auf der Scheibe anklicken, dann die richtige Stelle auf der Scheibe. Außerhalb des Double-Rings zählt 0.
- Fehlender Treffer: ohne Auswahl auf die Scheibe klicken.
- "Abpraller (0)" ergänzt einen Dart mit 0 oder setzt den ausgewählten auf 0.
- "Treffer löschen" entfernt den ausgewählten.

### Neustart und verrutschte Kamera

- Beim Start ordnet `live` die Kameras anhand der Kalibrierbilder zu, auch nach dem Umstecken. Die neuen IDs landen in `data/calibration/meta.json`.
- Ist die Zuordnung nicht eindeutig, zeigt der Browser Kalibrierbilder und aktuelle Bilder zur Auswahl.
- Bei ruhiger Szene prüft `live` die Lage der Drähte und Zahlen. Ab 3 px Verschiebung erscheint eine Warnung, die Kamera zählt nicht mit (Treffer höchstens "knapp").
- Verdeckt etwas die Scheibe, wartet die Auswertung. Bleibt das 5 s so, gilt die Kamera als verrutscht. Mit weniger als 2 Kameras wird nichts erkannt.
- Der Link in der Warnung kalibriert nur diese Kamera neu: Darts ziehen, "Bilder aufnehmen", 4 Klicks, "Speichern". Danach beginnt eine neue Aufnahme.

### Gespeicherte Aufnahmen

Nur bestätigte Aufnahmen landen in `data/turns/<Zeit>-<Aufnahme>/` (anderer Ort: `--turns`):

- Bilder: leere Scheibe (`empty1`), je Dart davor (`dartN-before`) und danach (`dartN-after`). Vollbilder (1280x720), Hintergrund samt Personen ist darauf. Ca. 24 MB je Aufnahme.
- `meta.json`: erkanntes (`recognized`) und bestätigtes (`confirmed`) Ergebnis samt Kalibrierung.
- Eine spätere Änderung setzt `verified` auf `false`, bis erneut bestätigt wird.

`data/` ist nicht in Git.

## Befehle

```sh
uv run finn-gewinnt cameras                    # Kameras mit unique ID auflisten
uv run finn-gewinnt web                        # Kalibrierung im Browser
uv run finn-gewinnt live                       # Aufnahme live im Browser
uv run finn-gewinnt measure --seconds 30       # Bildrate, Aussetzer, Zeitversatz
uv run finn-gewinnt snapshot --label empty     # Bildsatz nach data/<Zeit>/
uv run finn-gewinnt snapshot --label darts --out data/<Zeit>
uv run finn-gewinnt detect <Ordner>            # neuen Dart im Bildpaar erkennen
uv run finn-gewinnt evaluate                   # Trefferquote der geprüften Aufnahmen
```

- `measure` und `snapshot` nehmen die USB-Kameras, unter Windows nur gleichnamige (sonst zählt die eingebaute Laptop-Kamera mit). Andere Auswahl: `--cameras ID ID ID`, unter Windows jede ID in Anführungszeichen (`"..."`, in PowerShell `'...'`).
- `measure` endet mit Fehlercode, wenn eine Kamera unter 25 fps liefert oder länger als 1 s ausfällt.
- Kameras werden nur über die unique ID angesprochen, da der Index wechseln kann. `cam1` bis `cam3` folgen den sortierten IDs oder der Reihenfolge von `--cameras`. Die ID der USB-Kameras hängt am Anschluss, `live` erkennt die Kameras daher am Bild.
- `detect` vergleicht `<Kamera>-empty.png` mit `<Kamera>-darts.png` (`--before`, `--after`), nennt Feld, Punkte und Sicherheit und legt die Achsen als Kontrollbilder in `data/detect/` ab. Die Kalibrierung kommt aus der `meta.json` des Ordners, sonst `--calibration data/calibration`; `snapshot` speichert sie nicht mit.

## Künstliche Testsätze

Brauchen die Gruppe `synth` (Mitsuba). Verfahren und Ergebnisse: [Genauigkeit](genauigkeit.md#ausgangsquote-künstlicher-testsätze-2026-12-30).

```sh
uv run --group synth python -m tools.synth.generate referenz schwierig \
    --count 120 --seed 1 --out data/synth/referenz-schwierig
uv run finn-gewinnt evaluate --turns data/synth/referenz-schwierig
uv run python -m tools.synth.report data/synth/referenz-schwierig \
    --compare data/synth/baseline-referenz-schwierig.json
```

- Sätze `referenz` und `varianten`, Teile `schwierig` (120, Vielfaches von 6) und `wie-echt` (40).
- `--out` darf nicht bestehen, erst ein vollständiger Lauf legt ihn an.
- `--empties` und `--real`: Quellordner unter `--data` (Vorgabe `data`), siehe `--help`.
- `report --save <Datei>` hält einen Lauf für den späteren Vergleich fest.
- Kontrollsatz: `--seed 2 --out data/synth/kontrolle/<satz>-<teil>`, nur messen, nie daran einstellen.

## Testwürfe aufnehmen

Nach dem Kalibrieren:

```sh
uv run python tools/record.py
```

Führt durch 12 Würfe, meldet je Wurf das erkannte Feld und legt die Bildpaare unter `tests/fixtures/dart-NN/` ab. Das Skript öffnet selbst [testwuerfe/index.html](testwuerfe/index.html) mit den Zielfeldern.
