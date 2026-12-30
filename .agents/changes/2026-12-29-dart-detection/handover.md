# Übergabe

Stand 2026-12-30. Phase: implement, Umfang Tasks 14 bis 21 plus 22. Fertig und gemergt: 14 bis 19, 22. Offen: 20, 21. Es läuft kein Agent und kein CI (das Repo hat keine).

Unbestätigt vom Nutzer: nichts. Die Antworten unten stehen noch nicht in Design und Task-Dateien.

## Pausierte Tasks

Released. Resume these first. To take one, delete its row, commit, push.

| task | branch | worktree | done so far | next step | CI run |
|---|---|---|---|---|---|
| 20 | `task/2026-12-29-dart-detection-20` (`abc6520`, gepusht) | `.agents/worktrees/2026-12-29-dart-detection-20`, sauber | Generator, erste Sätze in `data/synth`, Ausgangsquote, Doku. Unabhängig geprüft: Quoten stimmen, Sätze reproduzierbar, gemergt ist nichts | Nachbesserung unten, begonnen, aber noch nichts geändert | keiner |

## Antworten des Nutzers (2026-12-30, "alle a")

1. Beide Testsätze ohne Einstiche im Draht (unter 0,5 mm zur Drahtmitte) neu erzeugen und die heutigen in `data/synth` ersetzen.
2. Voller Kontrollsatz mit anderem Startwert (rund 10 GB), nur messen, nie daran einstellen.
3. Ziele als Trefferzahl, Problemfälle über beide Sätze und nur die Darts, die den Fall ausmachen. Verschieben die neuen Sätze die Startzahlen deutlich: nachfragen.

   | Fall | heute | Ziel |
   |---|---|---|
   | eng | 64/80 | 71/80 |
   | verdeckt | 33/40 | 35/40 |
   | Rand | 111/120 | 117/120 |
   | Draht | 114/120 | nicht sinken |
   | geneigt | 112/120 | 116/120 |
   | angestoßen | 29/40 | 34/40 |
   | wie echt, je Satz | Referenz 116/120, Varianten 109/120 | mindestens 114/120 |
   | falsch, aber "sicher" | 4 | 0 |

4. Task 21 der Reihe nach, je Ursache eine eigene geprüfte Teilaufgabe: schiefe Achsen (`locate`), Flights statt Schaft samt Verdeckung, angestoßene Darts, Rand. Zerfallende Änderungen nur, wenn Ziele sonst verfehlt werden.

Ferner:

- Umsetzung und Prüfung nur mit Claude Sonnet 5.6. Pi nicht nutzen.
- Bilder früh zeigen: Pfad des Ordners nennen, sobald es welche gibt.
- Langsame Befehle kürzer halten: Tests vollständig, aber parallel in unabhängigen Teilen; Messskripte etwa 1 Minute, außer ein längerer Lauf ist für ein verlässliches Ergebnis nötig.

## Nächste Schritte

1. Task 20 nachbessern, neue Commits:
   - `throws.py`: `WIRE_MIN_MM` für alle Fälle und wie-echt, auch für die übrigen Darts der Aufnahme. Bisher nur im Fall "draht". Test je Fall
   - `generate.py`: je Dart in `synth` festhalten, ob er den Fall ausmacht (eng 2 und 3, verdeckt 3, angestoßen der stoßende, wie-echt keiner, sonst alle). `report.py`: Quote je Fall auch nur für diese Darts; Sätze ohne Markierung dürfen nicht abbrechen. Bisher kamen diese Zahlen aus Wegwerfskripten
   - `docs/genauigkeit.md`: Kategorie "Spitze in höchstens 1 Kamera sichtbar, nicht erkennbar" (9) ist falsch. Laut Prüfer sind nur etwa 4 wirklich schwer, der Rest sind Fehler der Erkennung. Selbst nachsehen. Nennen: 110 der 120 Rand-Darts haben Soll 0
   - Hash der Quellen auch über den Inhalt von `meta.json` und Kalibrierung, nicht nur Dateinamen
2. Sätze mit Startwert 1 neu, Kontrollsatz mit Startwert 2, dazu `evaluate` und `report --save` als Baselines. Der Generator schreibt nur in nicht vorhandene Ordner. Quoten, Ursachen und Doku danach aktualisieren.
3. Ziele ins Design, Task 20 prüfen lassen, mergen, Task-Datei nachziehen.
4. Task 21 je Ursache in Task-Dateien aufteilen. Alle ändern `dart_axis.py` oder `locate.py`, also nacheinander. Task 21 bleibt der Abschluss: Fixtures, Kontrollsatz, Ziele, Doku.
5. Ordner abschließen nach `.claude/rules/delivery-workflow.md`: README und CLAUDE.md prüfen, PR nach `main`. Den mergt der Nutzer.

## Gut zu wissen

- Bis Task 20 fertig ist, nicht live nach `data/turns` speichern: Neue Aufnahmen ändern die wie-echt-Würfe. Der Nutzer weiß das, vor dem Erzeugen trotzdem den Stand der Quellen prüfen (Doku, "Stand der Daten").
- `drjit.set_thread_count(1)` hängt, mindestens 2. `metal_ad_rgb` ist nicht wiederholbar.
- Mitsuba-Tests werden ohne `--group synth` übersprungen, ein grüner Lauf ohne die Gruppe sagt darüber nichts.
- Volle Suite: Testdateien in 4 parallelen Prozessen, etwa 2 statt 5 Minuten. Fertiges Skript, solange der Ordner besteht: `/private/tmp/claude-501/s/337469898713/scratchpad/gate.sh <Worktree>`.
- Dort auch die Fehlerbilder (`task20/fehler/`), Fehlerliste (`task20/wrong.json`) und die Prüfskripte (`verify20b/`).
- Frei waren 67 GB, `data/synth` belegt 9,6 GB.

## Gescheitert

- Künstliche Darts ununterscheidbar machen: zwei Blindproben, je 20 von 20 richtig zugeordnet. Keine weitere Runde, für die Fehlersuche genügt es.
- Pi: Server `aikeys.maibornwolff.de` war nicht erreichbar.

Blockiert, offene Fragen, nicht committete Änderungen: keine.
