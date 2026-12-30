# Übergabe

Stand 2026-12-30. Phase: implement, Umfang Tasks 14 bis 21 plus 22. Gemergt: 14 bis 20, 22. Offen: Ziel für "eng" (Task 20), danach Task 21.

Ziele: `synthetic-throws.md#ziele-je-problemfall`. Beim Nutzer angefragt: 75/80 oder 71/80 für "eng".

## Pausierte Tasks

Released. Resume these first. To take one, delete its row, commit, push.

| task | branch | worktree | done so far | next step | CI run |
|---|---|---|---|---|---|

## Antworten des Nutzers (2026-12-30, "alle a")

- Task 21 der Reihe nach, je Ursache eine eigene geprüfte Teilaufgabe: schiefe Achsen (`locate`), Flights statt Schaft samt Verdeckung, angestoßene Darts, Rand. Zerfallende Änderungen nur, wenn Ziele sonst verfehlt werden.

Ferner:

- Umsetzung und Prüfung nur mit Claude Sonnet 5.6. Pi nicht nutzen.
- Bilder früh zeigen: Pfad des Ordners nennen, sobald es welche gibt.
- Langsame Befehle kürzer halten: Tests vollständig, aber parallel in unabhängigen Teilen; Messskripte etwa 1 Minute, außer ein längerer Lauf ist für ein verlässliches Ergebnis nötig.

## Nächste Schritte

1. Ziel für "eng" ins Design, Task 20 auf `done`.
2. Task 21 je Ursache in Task-Dateien aufteilen. Alle ändern `dart_axis.py` oder `locate.py`, also nacheinander. Task 21 bleibt der Abschluss: Fixtures, Kontrollsatz, Ziele, Doku.
3. Ordner abschließen nach `.claude/rules/delivery-workflow.md`: README und CLAUDE.md prüfen, PR nach `main`. Den mergt der Nutzer.

## Gut zu wissen

- Nicht live nach `data/turns` speichern, solange Sätze neu erzeugt werden könnten: Neue Aufnahmen ändern die wie-echt-Würfe (Doku, "Stand der Daten").
- `drjit.set_thread_count(1)` hängt, mindestens 2. `metal_ad_rgb` ist nicht wiederholbar.
- Mitsuba-Tests werden ohne `--group synth` übersprungen, ein grüner Lauf ohne die Gruppe sagt darüber nichts.
- Volle Suite: Testdateien in 4 parallelen Prozessen, etwa 2 statt 5 Minuten. Fertiges Skript, solange der Ordner besteht: `/private/tmp/claude-501/s/476632256672/scratchpad/gate.sh <Worktree>`.
- Dort auch die Fehlerbilder (`task20/fehler/`) und Prüfskripte (`verify20/`).
- `data/synth` belegt rund 19 GB.

## Gescheitert

- Künstliche Darts ununterscheidbar machen: zwei Blindproben, je 20 von 20 richtig zugeordnet. Keine weitere Runde, für die Fehlersuche genügt es.
- Pi: Server `aikeys.maibornwolff.de` war nicht erreichbar.

Offene Frage: Ziel für "eng". Blockiert, nicht committete Änderungen: keine.
