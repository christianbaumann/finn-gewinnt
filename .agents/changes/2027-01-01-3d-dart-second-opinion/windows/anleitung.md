# Messungen am Windows-Rechner

Start: im Repo Claude Code öffnen und eingeben

> Führe `git pull --ff-only` aus, lies dann `.agents/changes/2027-01-01-3d-dart-second-opinion/windows/anleitung.md` und führe mich hindurch.

| Termin | Inhalt | Würfe |
|---|---|---|
| 1a | Zeit der Erkennung, alt gegen neu | keine |
| 1b | Zeit des 3D-Darts | keine |
| 1c | etwa 40 Bildserien, Ruhezeit auswerten | etwa 40 |
| 2 (später) | Abnahme, kurzes Spiel mit neuer Ruhezeit | 100 und mehr |

Ab hier: Anleitung für Claude.

## Regeln

- Ein Schritt nach dem anderen, kurze Nachrichten, Deutsch. Warten, bis der Nutzer fertig ist
- Alle Befehle führst du aus. Ausnahme: `serien` startet der Nutzer selbst
- Keinen Code ändern, nichts an Ergebnisse anpassen, keine Würfe, Serien oder Ergebnisdateien schönen oder löschen
- Uncommittete Änderungen des Nutzers nie anfassen: kein `checkout`, `stash`, `reset`, `restore`, `clean`
- Auch eine verfehlte Grenze ist ein Ergebnis. Nicht wiederholen, bis es passt; nur bei erkennbarer Störung, dann beide Dateien behalten
- Schlägt etwas fehl: Meldung zeigen, Ursache nennen, nicht umbauen. Bleibt es dabei, in `ergebnis-notizen.md` festhalten, was warum nicht gemessen wurde
- Lange Befehle im Hintergrund starten, sie laufen teils über 10 Minuten
- Server (`kalibrieren`, `werfen`, `spiel`) beenden: die Hintergrundaufgabe stoppen, dann darf http://127.0.0.1:8000 nicht mehr antworten. Er belegt sonst Port und Kameras

Befehle aus dem Hauptordner des Repos, `<helfer>` steht für

```sh
uv run --no-project python .agents/changes/2027-01-01-3d-dart-second-opinion/windows/helfer.py
```

Notizen in `windows/ergebnis-notizen.md` (keine Namen von Personen, keine Pfade).

## Start jeder Sitzung

1. Hauptordner auf `main`? `git pull --ff-only`. Scheitert eines davon, den Nutzer fragen
2. `<helfer> faellig`. "Nichts fällig": Ausgabe erklären, Ende. Nur Fälliges abarbeiten
3. `data/turns*` FEHLT: dem Nutzer empfehlen, `turns`, `turns-check`, `turns-check2` vom Mac nach `data\` zu kopieren (rund 2 GB, echte Würfe sind die bessere Grundlage). Sonst wird an `tests/fixtures` gemessen, die Ergebnisdatei nennt es
4. `<helfer> vorbereiten` (Worktrees `.agents/worktrees/windows-*`, `uv sync`, Chromium). Meldungen zum Merge und Warnungen weitergeben

## Termin 1a und 1b: Zeiten

Nutzer bitten: Netzteil angeschlossen, andere Programme schließen, während der Messung nichts tun. Nacheinander, nicht gleichzeitig:

1. `<helfer> vergleich` ([Grenzen](../../2027-01-01-faster-detection/design.md#abnahme-pr-1)). Exit 1: Abweichung in Feld oder Status, die Zeilen zeigen. Exit 2: Messfehler. Exit 3: Chromium fehlt, im genannten Stand (`vorher` = `windows-alt`, `nachher` = `windows-schnell`) `uv run playwright install chromium`, erneut. Nur wenn das nicht geht: `--ohne-browser`. Ohne Anzeigezeit entsteht `ergebnis-teil-vergleich-*`, 1a bleibt fällig
2. `<helfer> zeit3d` ([Grenze](../design.md#abbruchgrenzen-nach-schritt-1)). Steht im Ergebnis "OHNE faster-detection", sagen: die Zeit ist ohne die Beschleunigung

Die Zeilen "erfüllt/VERFEHLT" nennen. Dann [Ergebnisse zurück](#ergebnisse-zurück).

## Termin 1c: Bildserien

Ablauf und Eingaben: `docs/bedienung.md`, Abschnitt "Bildserien aufnehmen", im Worktree `.agents/worktrees/windows-serien`. Vorher lesen.

### Aufbau

1. Im Worktree `windows-alt`: `uv run finn-gewinnt cameras`, dann `uv run finn-gewinnt measure` (nötig: 25 fps)
2. `data/calibration` fehlt oder der Aufbau hat sich geändert: `<helfer> kalibrieren` im Hintergrund, Nutzer kalibriert auf http://127.0.0.1:8000, danach den Server beenden
3. Das Aufnahmewerkzeug fragt nach Eingaben: **der Nutzer startet es selbst in PowerShell** (nicht Git Bash). Gib ihm beide Zeilen mit dem echten Pfad zum Kopieren:

```powershell
cd "<Hauptordner>"
uv run --no-project python .agents/changes/2027-01-01-3d-dart-second-opinion/windows/helfer.py serien
```

### Dem Nutzer vorher sagen

- Enter erst drücken, wenn die Frage dasteht und du wurfbereit bist (Dart in der Hand, an der Linie). Ab Enter laufen 5 s, wirf nach etwa 1 bis 3 s
- Während Aufnahme und Speichern nichts tippen
- Feld: getroffenes Feld, `-` = kein neuer Dart, nur Enter fragt erneut. `v` verwirft die letzte Serie
- Meldet das Werkzeug "Bewegung bis an den Rand": Feld eintippen, dann `v` und die Serie wiederholen. Sie verfälscht sonst die Auswertung
- Kameras, Scheibe und Licht nicht verändern

### Probeserien

Im gestarteten Werkzeug, nach der Frage zur leeren Scheibe und vor der Wurfliste. Nach jeder Prüfung den Nutzer fragen, was passiert ist, und in die Notizen:

1. Einmal werfen, dann `v`. Reicht die Zeit nicht von der Tastatur zur Linie: zweite Person drückt Enter, oder Rechner näher an die Linie
2. Prüfung Tippen: werfen und während Aufnahme und Speichern mehrmals Enter drücken. Danach darf keine Feldfrage beantwortet sein und keine neue Aufnahme laufen. Dann `v`
3. Prüfung ohne Bewegung: Enter, nichts tun. Es darf nichts gespeichert werden ("Keine Bewegung")

Schlägt 2 oder 3 fehl: festhalten, Nutzer fragen, ob er trotzdem aufnimmt

### Wurfliste (40 Serien)

Sieben Runden, je 5 Serien, Feld danach eintippen:

| Serie | Was | Feld |
|---|---|---|
| 1 | Dart 1 werfen, Hand aus dem Bild | getroffenes Feld |
| 2 | Dart 2 werfen, Dart 1 bleibt | getroffenes Feld |
| 3 | Dart 3 werfen | getroffenes Feld |
| 4 | Hand vor der Scheibe, kurz stillhalten, wieder weg. Darts bleiben | `-` |
| 5 | Alle Darts ziehen, Hand weg | `-` |

Dann 5 Serien "wackelnder Dart": so werfen, dass er lange nachschwingt (locker stecken lassen), Feld eintippen, vor der nächsten Serie ziehen. Zum Schluss `q`.

Abweichend variieren: verschiedene Felder, auch dicht beieinander; in zwei Runden die Hand nah an die steckenden Darts. Abpraller: `-`.

### Auswerten

1. `<helfer> ruhezeit` (dauert, Hintergrund). Fehlt `compare_quiet` noch: festhalten, später `vorbereiten` und erneut. Unter 35 Serien entsteht nur `ergebnis-teil-ruhezeit-*`, 1c bleibt fällig
2. Jede Zeile unter "Abweichungen" und "Schon mit 0,30 s falsch" ansehen: Bilder in `data/series/<Serie>/cam*-NNNN.png` rund um den Zeitpunkt (`times` in `meta.json`), dazu `cam*-empty.png`. Je Fall in die Notizen: Serie, Wert, was im Bild ist (Hand, Wackeln, Verdeckung), Unsicheres als Vermutung
3. Ist ein Sollfeld offensichtlich falsch eingetippt: in die Notizen, Nutzer fragen, `meta.json` nicht still ändern
4. Nur berichten, am Code nichts ändern. Empfehlung dazu: eine Stufe (0,05 s) über dem kleinsten sicheren Wert bleiben, 0,00 s hätte keine Reserve
5. Serien bleiben am Rechner (`data/`, nie committen)

## Termin 2: Abnahme und Spiel

Grenzen: [design.md, Abnahme](../design.md#abnahme). Auf mehrere Tage verteilbar.

Vor dem ersten Wurf Darts festlegen: mindestens 2 verschiedene, einer davon nie benutzt. Notizen: Bezeichnung, neu ja/nein.

### Je Sitzung

1. `<helfer> stand`. Warnungen dem Nutzer vorlegen
2. Kameras und Kalibrierung wie unter [Aufbau](#aufbau), Punkte 1 und 2
3. Scheibe leeren lassen, `<helfer> werfen` im Hintergrund, Nutzer öffnet http://127.0.0.1:8000
4. Dem Nutzer einmal sagen:
   - werfen, jeden Dart prüfen, falsche oder fehlende korrigieren
   - **"Aufnahme bestätigen" vor dem Ziehen**, sonst zählt die Aufnahme nicht
   - Dartwechsel ansagen
5. Auf "Stand?" oder nach einer Runde: `<helfer> stand`. Bei jedem Dartwechsel in die Notizen: `Würfe 1-36: Dart A`. Steigen die unbestätigten Aufnahmen: ans Bestätigen erinnern
6. Ende: Server beenden, `stand`, Notizen, Ergebnisse zurück (auch unfertig)

Alle Sitzungen mit demselben Code: `vorbereiten` hält den Stand des ersten Wurfs, `werfen` und `auswerten` brechen bei Abweichung ab. `data/turns-check3` nicht anfassen. Braucht es doch eine Codeänderung, zählen die bisherigen Würfe nicht als Abnahme: Nutzer entscheidet.

### Auswerten, ab 100 bestätigten Würfen

1. `<helfer> auswerten`: neuer Stand, alter Stand an denselben Würfen, Zeit. Unter 100 Würfen entstehen nur `ergebnis-teil-*`, Termin 2 bleibt fällig
2. Jeden Fehler des neuen Stands ansehen: `data/turns-check3/<Aufnahme>/` (`cam*-dartN-before.png`, `-after.png`, `cam*-empty*.png`). Je Fehler in die Notizen: Wurf, Soll, erkannt, mit oder ohne Hinweis, Ursache aus dem Bild. Nichts nachstellen
3. Dem Nutzer vorlegen: nötige Hinweise, unnötige Hinweise, Fehler ohne Hinweis, Quote neu und alt, langsamster Dart. Er entscheidet, wie viele Hinweise er braucht: Entscheidung in die Notizen
4. Ist ein Feld falsch bestätigt worden: nur in den Notizen vermerken

### Kurzes Spiel (nur wenn `faellig` es nennt)

Server von `werfen` vorher beenden. Kameras und Kalibrierung wie unter [Aufbau](#aufbau), Punkte 1 und 2. `<helfer> spiel` im Hintergrund, Nutzer spielt auf http://127.0.0.1:8000 einige Aufnahmen. Fragen: doppelte oder übersehene Darts? Antwort an die neue `ergebnis-teil-spiel-*.txt` anhängen, Datei in `ergebnis-spiel-*.txt` umbenennen, Server beenden. Startet der Server nicht oder wurde nicht gespielt: nicht umbenennen

## Ergebnisse zurück

1. Neue Dateien in `windows/` zeigen (`ergebnis-*`, `fehler-*`, `sitzungen.json`). Auf Benutzernamen, Pfade, Personennamen prüfen. Bilder und `data/` nie committen
2. Fragen: "Committen und auf main pushen?" Erst nach Ja
3. `git log origin/main..main`: liegen dort fremde Commits, fragen
4. Nur diesen Ordner:

```sh
git add .agents/changes/2027-01-01-3d-dart-second-opinion/windows
git commit -m "<was gemessen wurde und Ergebnis>" -- .agents/changes/2027-01-01-3d-dart-second-opinion/windows
git pull --rebase
git push origin main
```

`git pull --rebase` scheitert bei anderen uncommitteten Änderungen: dann `git pull --no-rebase`. Bei Konflikt abbrechen (`git merge --abort` bzw. `git rebase --abort`) und den Nutzer fragen.

## Nach Unterbrechung

Neue Sitzung mit dem Startsatz. `faellig`, `stand` und die Notizen zeigen, wo es weitergeht. Serien nachholen: `<helfer> serien` erneut, neue Serien kommen dazu (`ruhezeit` wertet alle aus).
