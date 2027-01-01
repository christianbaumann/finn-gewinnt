# Bedienung

## Start

- `uv run finn-gewinnt start` kalibriert zuerst, wenn die Kalibrierung fehlt, unlesbar ist oder nicht alle 3 Kameras hat (die Ursache steht im Terminal), und zeigt sonst gleich die Spielseite.
- Nach "Speichern" folgt die Spielseite unter derselben Adresse. Andere offene Tabs neu laden.
- `--port`, `--data` (Kalibrierung) und `--turns` (Aufnahmen) wie bei `live`.
- Fehlen die Kameras oder lassen sie sich nicht öffnen, zeigt die Seite "Keine Kameras" mit der Meldung: "Erneut suchen" oder "Simulation starten".

## Simulation

- Drei Wege: `uv run finn-gewinnt start --simulate`, "Simulation starten" auf "Keine Kameras" oder der Schalter "Simulation" auf Spielseite und Erstkalibrierung. Zurück: "Kamerabetrieb".
- Ein Klick auf die gezeichnete Scheibe zählt als erkannter Dart, "Nächste Aufnahme" entspricht dem Ziehen der Darts. Korrigieren, 501, Rückgängig, Ansagen und Ergebnis wie mit Kameras, "Aufnahme bestätigen" gibt es nicht.
- Spieler und Spiele liegen getrennt unter `data/simulation/`, Spieler dort neu anlegen.
- Beim Wechsel gehen nur die Darts der offenen Aufnahme verloren, das laufende Spiel des Kamerabetriebs geht danach weiter. Die Kameras sind in der Simulation frei.
- Die Schalter gibt es nur unter `start`, nicht unter `live`.

## Kalibrieren

- Klickpunkte: die Drähte 20/1, 6/10, 3/19 und 11/14 am äußeren Rand des Triple-Rings.
- Nach dem ersten Speichern markieren große Kreise und ein Pfeil die ungefähren Stellen, auch nach dem Umstecken.
- Ein Klick ins Bild zeigt Feld und Punkte. Um eine gerade Zahl Felder gedrehte Klicks (z. B. Beginn bei 3/19) erkennt nur das Auge an den Zahlen.
- Einzeln, etwa zur Fehlersuche: `uv run finn-gewinnt web`.
- Ablage: `data/calibration/` (Kalibrierung und zugeschnittene Referenzbilder).
- Ohne Kameras: `uv run finn-gewinnt web --replay tests/fixtures/throw-01`.
- Die Ringradien in `domain/board.py` sind an einer Winmau Blade 6 gemessen (Drahtmitte). Andere Scheiben vorher prüfen.

### Neu kalibrieren

Auf der Spielseite "Kalibrierung" aufklappen, eine Kamera (`cam1` bis `cam3`) oder "alle" wählen, etwa nach dem Umhängen der Scheibe.

1. Darts ziehen.
2. "Bilder aufnehmen", je Kamera 4 Klicks, "Speichern".

Danach erscheint wieder die Spielseite, das Spiel läuft weiter. Eine neue Aufnahme beginnt, noch nicht gewertete Darts werden gewertet. "Zurück" verlässt die Kalibrierung ohne Änderung.

## Spielen

- Beim Start der Spielseite muss die Scheibe leer sein. Wer `web` und `live` einzeln nutzt, beendet `web` vorher, beide brauchen die Kameras.
- Korrigieren und Bestätigen gehen nur vor dem Ziehen der Darts. Im 501-Spiel holt "Rückgängig" die vorige Aufnahme zurück.
- Nach dem Ziehen beginnt die nächste Aufnahme von selbst, sonst "Nächste Aufnahme" drücken.
- "unklar": Position nicht bestimmbar, der Dart zählt 0.

### 501

- "501 spielen" aufklappen, gespeicherte Spieler mit "Auswählen" aufstellen (1 bis 4) oder neue Namen eingeben ("Hinzufügen" oder Enter), mit den Pfeilen in die Startreihenfolge bringen.
- "Abwählen" nimmt aus der Aufstellung, "Entfernen" löscht den gespeicherten Namen. Gespeicherte Spiele bleiben dabei unverändert.
- Gewinn-Legs wählen, "Spiel starten". "bis alle fertig sind" gibt es mit 1 Leg ab 3 Spielern: Fertige werden übersprungen, bis nur noch einer übrig ist.
- Regeln: Je Spieler wählbar neben dem Namen, ob "Double Out" gilt (Standard). Mit Double Out ist unter 0, Rest 1 oder Rest 0 ohne Double überworfen und zählt 0. Ohne (Single Out) macht jedes Feld aus, überworfen ist nur unter 0, und die Doppelquote entfällt. Jedes neue Leg beginnt der nächste Spieler.
- Gewertet wird erst beim Ziehen der Darts, dann ist der Nächste dran. Bis dahin ändert eine Korrektur auch Überworfen und Finish.
- Ohne erkannten Dart bleibt der Spieler beim Ziehen dran. "Nächste Aufnahme" wertet dann 0, nach dem Ziehen also nicht noch einmal drücken.
- Ergänzte Darts zählen wie erkannte.
- Anzeige: Rest, gewonnene Legs, Average des Spiels (Punkte / Darts x 3), letzte Aufnahme, Checkout-Vorschlag und Abstand des Werfers zum besten Gegner.
- Nach dem letzten Finish und dem Ziehen erscheint das Ergebnis: Rangliste nach Legs, bei Gleichstand nach dem kleineren Rest im letzten Leg, bei "bis alle fertig sind" nach der Reihenfolge der Finishes. Allein ohne Rangliste.
- Werte je Spieler: Average je Spiel und je Leg, höchste Aufnahme, 100+ (100 bis 139), 140+ (140 bis 179), 180, höchstes Finish (Rest vor der Aufnahme) und Doppelquote (Finishes je Dart bei Rest 50 oder geradem Rest bis 40, fehlende Darts zählen beim Rest nach der Aufnahme, ohne solchen Dart "-").
- "Revanche" startet mit denselben Spielern und Einstellungen, "Neues Spiel" führt zum Spielstart.
- "Rückgängig" holt die vorige Aufnahme mit ihren Darts zurück, siehe [Falsche Aufnahme](#falsche-aufnahme-nachträglich-korrigieren).
- Ansagen: "Game On", die Punkte nach dem 3. Dart (nach einer Korrektur erneut), "0" bei Überworfen, "Game Shot" beim Finish ("Game Shot and the Match" beim letzten), 2 s nach dem Wechsel "You require" mit dem Rest, wenn er mit 3 Darts zu beenden ist. Fehlende Dateien ([Ansagen](ansagen.md)) bleiben still.
- 180: oben auf der Spielseite "KI-Stimme" (Vorgabe) oder "Echte Aufnahme", auch während des Spiels. "Echte Aufnahme" spielt zufällig einen [Clip](ansagen.md#echte-aufnahmen-für-die-180). Die Wahl merkt sich der Browser.
- Nach einem Neuladen sperrt der Browser womöglich den Ton, dann "Ton einschalten" drücken. Jedes offene Fenster spricht.
- "Beenden" bricht das Spiel ohne Rückfrage ab, es läuft auch nach einem Neustart nicht weiter.

### Ablage und Fortsetzen

- Spieler: `data/players.json`. Spiele: je eine Datei `data/games/<Zeit>.json` mit Einstellungen, allen Aufnahmen und dem Stand `läuft`, `fertig` oder `abgebrochen`.
- Geschrieben wird nach jeder gewerteten Aufnahme und nach "Rückgängig". `data/` liegt in dem Ordner, aus dem `start` oder `live` gestartet wird, `--data` und `--turns` ändern das nicht.
- Beim Start setzt `live` das jüngste Spiel fort, wenn es noch läuft. Nur die Darts der offenen Aufnahme gehen verloren. Unlesbare Dateien meldet das Terminal und überspringt sie.
- Lässt sich nicht speichern, steht das oben auf der Seite, das Spiel läuft weiter. Scheitert es bei "Beenden", setzt ein Neustart das Spiel fort: dann nochmals "Beenden".

### Falsche Aufnahme nachträglich korrigieren

1. Darts ziehen. Sind in der laufenden Aufnahme schon neue Darts erfasst, ist "Rückgängig" gesperrt: die Darts mit dem Mülleimer in ihrer Zeile entfernen, oder, vor dem Spielende, sie werten und zweimal "Rückgängig" drücken (dann neu eingeben).
2. "Rückgängig": der vorige Spieler ist wieder dran, seine Darts stehen in der Liste. Erneut drücken geht weiter zurück, auch über Leg-Grenzen, nach dem Spielende und bis zum Spielbeginn.
3. Darts ändern, löschen oder ergänzen, wie unter "Korrigieren". Danach ist "Rückgängig" bis zur Wertung gesperrt, solange Darts in der Liste stehen.
4. "Nächste Aufnahme" drücken. Mit neu geworfenen Darts reicht auch das Ziehen.

- Wer mehrere Aufnahmen zurückgeht, gibt die späteren neu ein.
- Fiel der erste Dart heraus und das Spiel hat weitergeschaltet: "Rückgängig", die übrigen Darts werfen.
- Zurückgeholte Aufnahmen lassen sich nicht bestätigen. Korrekturen darin werden mit Bildern gespeichert, solange diese noch da sind: für die letzten 3 gewerteten Aufnahmen, nicht nach Neustart oder Neukalibrierung. War die Aufnahme bestätigt, nimmt eine Änderung oder ein weiteres "Rückgängig" sie aus `evaluate`.

### Korrigieren

- Falscher Treffer: in der Liste oder seinen Punkt auf der Scheibe anklicken, dann die richtige Stelle auf der Scheibe. Außerhalb des Double-Rings zählt 0.
- Fehlender Treffer: ohne Auswahl auf die Scheibe klicken.
- "Abpraller (0)" ergänzt einen Dart mit 0 oder setzt den ausgewählten auf 0.
- Hat ein Abpraller nur einen steckenden Dart verschoben, wird kein Treffer gemeldet: "Abpraller (0)".
- Der Mülleimer in einer Zeile löscht diesen Treffer, ohne Rückfrage.

### Neustart, verrutschte und schwarze Kamera

- Beim Start ordnet `live` die Kameras anhand der Kalibrierbilder zu, auch nach dem Umstecken. Die neuen IDs landen in `data/calibration/meta.json`.
- Ist die Zuordnung nicht eindeutig, zeigt der Browser Kalibrierbilder und aktuelle Bilder zur Auswahl.
- Bei ruhiger Szene prüft `live` die Lage der Drähte und Zahlen. Ab 3 px Verschiebung erscheint eine Warnung, die Kamera zählt nicht mit (Treffer höchstens "knapp").
- Verdeckt etwas die Scheibe, wartet die Auswertung. Bleibt das 5 s so, gilt die Kamera als verrutscht. Mit weniger als 2 Kameras wird nichts erkannt.
- Der Link in der Warnung kalibriert nur diese Kamera neu, siehe [Neu kalibrieren](#neu-kalibrieren).
- Liefert eine Kamera nur schwarze Bilder, erscheint ein roter Balken und die Ansage "Camera one is black" (bzw. two, three), erneut bei jedem Spielstart. Die Kamera zählt nicht mit. USB-Kabel neu stecken oder neu starten, neu kalibrieren hilft nicht. Beides steht im Log.
- Kommt wieder ein Bild, verschwindet der Balken mit der Ansage "Camera one is back". Die Kamera zählt ab der nächsten leeren Scheibe.

### Gespeicherte Aufnahmen

Bestätigte und korrigierte Aufnahmen (Treffer geändert, ergänzt oder gelöscht) landen in `data/turns/<Zeit>-<Aufnahme>/` (anderer Ort: `--turns`):

- Bilder: leere Scheibe (`empty1`), je Dart davor (`dartN-before`) und danach (`dartN-after`). Vollbilder (1280x720), Hintergrund samt Personen ist darauf. Ca. 24 MB je Aufnahme.
- `meta.json`: erkanntes (`recognized`) und bestätigtes (`confirmed`) Ergebnis samt Kalibrierung.
- Nur Bestätigen setzt `verified` auf `true`, nur solche Aufnahmen wertet `evaluate` aus. Eine spätere Änderung setzt es auf `false`, bis erneut bestätigt wird.
- Ein von Hand ergänzter Treffer hat nur Bilder, wenn die Erkennung eine Änderung im Bild bemerkt hat.

`data/` ist nicht in Git.

## Befehle

```sh
uv run finn-gewinnt start                      # kalibrieren, falls nötig, dann spielen
uv run finn-gewinnt start --simulate           # spielen ohne Kameras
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

### Gemessene Sätze neu erzeugen

Die Sätze zu den Ergebnissen in [Genauigkeit](genauigkeit.md) sind gelöscht, nur die Vergleichsläufe `baseline-*.json` liegen noch in `data/synth`. Bytegleich entstehen sie nur mit dem Code von `e851281`: Die wie echt verteilten Würfe schätzen die Neigung mit der Erkennung, und die hat sich seitdem geändert.

Vorher prüfen, dass die Quellaufnahmen noch zu den [Hashes](genauigkeit.md#stand-der-daten) passen. Dann im Hauptordner (bash oder zsh, 19 GB, rund 40 Minuten):

```sh
root=$PWD
git worktree add --detach .agents/worktrees/synth e851281
cd .agents/worktrees/synth
for set in referenz varianten; do
  for run in "1 $root/data/synth" "2 $root/data/synth/kontrolle"; do
    seed=${run%% *} out=${run#* }
    uv run --group synth python -m tools.synth.generate $set schwierig \
        --count 120 --seed $seed --data "$root/data" --out "$out/$set-schwierig"
    uv run --group synth python -m tools.synth.generate $set wie-echt \
        --count 40 --seed $seed --data "$root/data" --out "$out/$set-wie-echt"
  done
done
cd "$root"
git worktree remove .agents/worktrees/synth
```

Danach mit dem aktuellen Code auswerten, wie oben. Mit anderer Anzahl (`--count`) entstehen andere Würfe.

## Ruhezeiten vergleichen

```sh
uv run python -m tools.compare_quiet
```

Spielt die Bildserien unter `data/series/` (anderer Ort: `--series`) mit Ruhezeiten von 0,3 s bis 0 s ab und nennt den kleinsten Wert, der keinen Wurf anders liest als 0,3 s. Das Programm selbst bleibt unverändert.

## Testwürfe aufnehmen

Nach dem Kalibrieren:

```sh
uv run python tools/record.py
```

Führt durch 12 Würfe, meldet je Wurf das erkannte Feld und legt die Bildpaare unter `tests/fixtures/dart-NN/` ab. Das Skript öffnet selbst [testwuerfe/index.html](testwuerfe/index.html) mit den Zielfeldern.

## Bildserien aufnehmen

Echte Würfe und Handbewegungen Bild für Bild mit Zeiten, um kürzere Ruhezeiten zu prüfen. Nach dem Kalibrieren, `start`, `live` und `web` vorher beenden (sie belegen die Kameras):

```sh
uv run python -m tools.record_series
```

- Aus einem anderen Worktree den Hauptordner angeben, unter Windows in Anführungszeichen: `--data "C:\...\finn-gewinnt\data\calibration" --out "C:\...\finn-gewinnt\data\series"`.
- Die Kameras werden wie bei `live` anhand der Kalibrierbilder zugeordnet, auch nach dem Umstecken. Ist eine verrutscht oder nicht zuzuordnen, bricht das Werkzeug ab: neu kalibrieren.
- Zuerst die leere Scheibe (gilt für alle Serien, danach Kameras und Scheibe nicht bewegen und das Licht lassen). Sieht sie nicht leer aus: Darts ziehen, Enter (`t` = trotzdem). Dann je Serie: Enter, innerhalb von 5 s werfen, getroffenes Feld eintippen.
- `-`, wenn kein neuer Dart steckt: Handbewegung, Dart ziehen, Abpraller. `0`: Dart steckt neben der Wertung. Nur Enter fragt erneut.
- Erst tippen, wenn die Frage erscheint: während Aufnahme und Speichern Getipptes wird verworfen (nicht in Git Bash, dort PowerShell oder Eingabeaufforderung nehmen).
- Vor den echten Würfen eine Probeserie: reichen 5 s vom Enter bis zum Wurf? Danach mit `v` verwerfen.
- `v` verwirft die zuletzt gespeicherte Serie (mehrfach möglich), `q` beendet.
- "Keine Bewegung": nichts gespeichert. "Bewegung bis an den Rand": zu früh oder zu spät geworfen, mit `v` verwerfen und wiederholen.

Rund 40 Serien, gemischt:

| Fall | Ablauf je Serie | Feld |
|---|---|---|
| Darts 1 bis 3 | Enter, ein Dart werfen, Hand aus dem Bild. Darts 2 und 3 je eine eigene Serie, die früheren bleiben stecken | getroffenes Feld |
| Hand im Bild | Enter, Hand vor der Scheibe bewegen, auch kurz stillhalten, wieder weg | `-` |
| Dart ziehen | Mit steckenden Darts: Enter, alle ziehen, Hand weg | `-` |
| Wackelnder Dart | Enter, so werfen, dass der Dart lange nachschwingt (z. B. locker steckend) | getroffenes Feld |

Ablage: `data/series/<Zeit>/` (nicht in Git), je Serie etwa 120 bis 200 MB, dazu kurz rund 1,5 GB Arbeitsspeicher.

- `cam1-empty.png` (leere Scheibe), `cam1-0001.png` ff. (volle Bilder), entsprechend `cam2` und `cam3`.
- `meta.json`: Kalibrierung, `times` (je Kamera Sekunden je Bild ab dem ersten, gemessen beim Eintreffen des Bilds im Programm, nicht bei der Belichtung) und `expected` (Feld oder `null`).
- Gespeichert wird von 0,5 s vor der ersten bis 1 s nach der letzten Bewegung. Unvollständige Serien liegen nie unter `data/series/`.
