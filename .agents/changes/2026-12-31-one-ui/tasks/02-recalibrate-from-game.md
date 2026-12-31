---
id: 02
dependencies: []
---

# Task 02: Neu kalibrieren aus dem Spiel

**Ergebnis:** Die Spielseite bietet jederzeit an, eine oder alle drei Kameras neu zu kalibrieren; das Spiel läuft danach weiter.

## References

* `design.md#neu-kalibrieren-aus-dem-spiel`
* `design.md#oberfläche`
* `src/finn_gewinnt/web/app.py`: `create_app`, `capture`, `save`
* `web/server.py`: `create_session_app`
* `web/static/live.html`, `live.js`, `app.js`, `index.html`
* `tests/test_web.py`, `tests/test_browser.py`
* Feature-Dateien: keine

## Work

* [ ] `create_app` nimmt erlaubte Kamerazahlen, eingebettet 1 und 3
* [ ] Knopf "Kalibrierung" auf der Spielseite mit cam1, cam2, cam3, "alle"; nur wenn die Sitzung Kameras hat
* [ ] Eingebettete Kalibrierung: "Zurück" ohne Speichern, nach "Speichern" zurück zur Spielseite, Hinweis "Darts ziehen"
* [ ] `docs/bedienung.md`: Neu kalibrieren

## Verification

* [ ] Während eines 501-Spiels alle drei Kameras in einem Durchgang speichern: Spielstand bleibt
* [ ] Eine einzelne Kamera lässt sich weiter neu kalibrieren, auch über die Verrutscht-Warnung
* [ ] "Zurück" ändert weder Kalibrierung noch Spiel
* [ ] `web` verlangt weiter 3 Kameras
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
