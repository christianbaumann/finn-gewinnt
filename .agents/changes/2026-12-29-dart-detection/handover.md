# Übergabe

Stand 2026-12-30. Phase: implement, Umfang Tasks 14 bis 21 plus 22 bis 28. Gemergt: 14 bis 20, 22 bis 28, dazu die Abnahme aus 21. Offen: Rückfrage zum Kontrollsatz, dann PR.

Ziele: `synthetic-throws.md#ziele-je-problemfall`.

## Pausierte Tasks

Released. Resume these first. To take one, delete its row, commit, push.

| task | branch | worktree | done so far | next step | CI run |
|---|---|---|---|---|---|

## Antworten des Nutzers (2026-12-30, "alle a")

- Task 21 der Reihe nach, je Ursache eine eigene geprüfte Teilaufgabe: schiefe Achsen (`locate`), Flights statt Schaft samt Verdeckung, angestoßene Darts, Rand. Fehlen danach Ziele, weiter nachbessern, bis alle erreicht sind, zuerst zerfallende Änderungen.
- "sicher" bleibt bei 2 mm plus Linienabstand.

Ferner:

- Umsetzung und Prüfung nur mit Claude Sonnet 5.6. Pi nicht nutzen.
- Bilder früh zeigen: Pfad des Ordners nennen, sobald es welche gibt.
- Langsame Befehle kürzer halten: Tests vollständig, aber parallel in unabhängigen Teilen; Messskripte etwa 1 Minute, außer ein längerer Lauf ist für ein verlässliches Ergebnis nötig.

## Nächste Schritte

1. Antwort des Nutzers zu "angestoßen" im Kontrollsatz (29 statt 30 von 40) abwarten, dann Task 21 auf `done`. Am Kontrollsatz nicht einstellen.
2. Ordner abschließen nach `.claude/rules/delivery-workflow.md`: README und CLAUDE.md prüfen, PR nach `main`. Den mergt der Nutzer.

## Gut zu wissen

- Nicht live nach `data/turns` speichern, solange Sätze neu erzeugt werden könnten: Neue Aufnahmen ändern die wie-echt-Würfe (Doku, "Stand der Daten").
- `drjit.set_thread_count(1)` hängt, mindestens 2. `metal_ad_rgb` ist nicht wiederholbar.
- Mitsuba-Tests werden ohne `--group synth` übersprungen, ein grüner Lauf ohne die Gruppe sagt darüber nichts.
- Je Task nur relevante Tests, die volle Suite läuft unter Windows in GitHub Actions bei Push auf den Feature-Branch (`gh run list`).
- Volle Suite am Mac: Testdateien in 4 parallelen Prozessen, etwa 2 statt 5 Minuten. Fertiges Skript, solange der Ordner besteht: `/private/tmp/claude-501/s/476632256672/scratchpad/gate.sh <Worktree>`.
- Dort auch die Fehlerbilder (`task20/fehler/`) und Prüfskripte (`verify20/`).
- `data/synth` belegt rund 19 GB.
- Fixtures erzeugen: `/private/tmp/claude-501/s/476632256672/scratchpad/task24/make_fixture.py`.
- Verbliebene Fehler nach Ursache und Prototypen (Stand Task 25): `/private/tmp/claude-501/s/476632256672/scratchpad/rest/`.

## Gescheitert

- Künstliche Darts ununterscheidbar machen: zwei Blindproben, je 20 von 20 richtig zugeordnet. Keine weitere Runde, für die Fehlersuche genügt es.
- Pi: Server `aikeys.maibornwolff.de` war nicht erreichbar.

Offene Frage: PR trotz "angestoßen" 29 statt 30 von 40 im Kontrollsatz? Blockiert, nicht committete Änderungen: keine.
