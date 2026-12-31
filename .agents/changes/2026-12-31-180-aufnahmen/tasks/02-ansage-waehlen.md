---
id: 02
status: done
dependencies: []
---

# Task 02: 180-Ansage wählbar machen

**Ergebnis:** Auf der Spielseite lässt sich für die 180 zwischen KI-Stimme und echter Aufnahme wählen; die echte spielt zufällig einen Clip.

## References

* `design.md#ablauf`
* `design.md#einstellung-im-browser`
* `design.md#auswahl-in-der-kopfzeile`
* `design.md#zufall-und-rückfall`
* `src/finn_gewinnt/web/static/live.html`: `header`
* `src/finn_gewinnt/web/static/calls.js`: `sound`
* `tests/test_browser.py`: `serve_calls`
* `docs/bedienung.md`, `README.md`
* Feature-Dateien: keine

Schnittstelle aus Task 01, in den Tests per `page.route` nachgestellt: `GET /api/recordings` liefert `["180-1.mp3", ...]`, die Dateien liegen unter `ansagen-echt/<name>`.

## Work

* [x] Auswahl "180: KI-Stimme / Echte Aufnahme" in der Kopfzeile, Standard KI-Stimme, in `localStorage` gemerkt
* [x] `calls.js` holt die Liste beim Laden und wählt bei `180.mp3` je Ansage zufällig einen Clip
* [x] Rückfall auf `ansagen/180.mp3`, wenn die Liste leer ist oder sich nicht holen lässt
* [x] Browsertests
* [x] `docs/bedienung.md` und `README.md`: Auswahl und Verweis auf `docs/ansagen.md`

## Verification

* [x] Ohne Wahl spielt eine 180 die KI-Stimme
* [x] Mit "Echte Aufnahme" spielt jede 180 einen der gelisteten Clips, über mehrere 180 nicht immer denselben (Zufall im Test festgelegt)
* [x] Die Wahl bleibt nach dem Neuladen und ist während des Spiels änderbar
* [x] Ohne Clips oder ohne Route `/api/recordings` spielt die KI-Stimme
* [x] Alle anderen Ansagen bleiben unverändert
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün

**Notes:** Commit 7185791. Verifiziert über `test_recorded_180_plays_a_random_clip_and_is_remembered` und `test_recorded_180_falls_back_to_the_voice` (Windows-Lauf 52947324716, 19 passed). Keine Abweichung vom Design.
