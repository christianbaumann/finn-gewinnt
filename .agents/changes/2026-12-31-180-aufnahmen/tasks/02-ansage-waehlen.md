---
id: 02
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

* [ ] Auswahl "180: KI-Stimme / Echte Aufnahme" in der Kopfzeile, Standard KI-Stimme, in `localStorage` gemerkt
* [ ] `calls.js` holt die Liste beim Laden und wählt bei `180.mp3` je Ansage zufällig einen Clip
* [ ] Rückfall auf `ansagen/180.mp3`, wenn die Liste leer ist oder sich nicht holen lässt
* [ ] Browsertests
* [ ] `docs/bedienung.md` und `README.md`: Auswahl und Verweis auf `docs/ansagen.md`

## Verification

* [ ] Ohne Wahl spielt eine 180 die KI-Stimme
* [ ] Mit "Echte Aufnahme" spielt jede 180 einen der gelisteten Clips, über mehrere 180 nicht immer denselben (Zufall im Test festgelegt)
* [ ] Die Wahl bleibt nach dem Neuladen und ist während des Spiels änderbar
* [ ] Ohne Clips oder ohne Route `/api/recordings` spielt die KI-Stimme
* [ ] Alle anderen Ansagen bleiben unverändert
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
