---
id: 01
status: done
dependencies: []
---

# Task 01: Direkte `cv2`-Bildzugriffe verbieten

**Ergebnis:** Ein direkter Aufruf von `cv2.imread` oder `cv2.imwrite` lässt `ruff check` scheitern, mit Verweis auf `image_file.py`. So fällt der Umlaut-Fehler von Windows schon am Mac auf.

## References

* `design.md#linter-regel-gegen-cv2imread-und-cv2imwrite`
* `pyproject.toml` (`[tool.ruff.lint]`)
* `CLAUDE.md` (Hinweis zu `image_file.py`)
* `src/finn_gewinnt/image_file.py` (nur lesen)
* Feature-Dateien: keine, das Projekt hat keine `.feature`-Dateien

## Work

* [x] Ruff-Regel `TID251` in `pyproject.toml` aktivieren, `cv2.imread` und `cv2.imwrite` sperren, Meldung nennt `image_file.read_image` bzw. `write_image`
* [x] Im Hinweis in `CLAUDE.md` ergänzen, dass Ruff das erzwingt

## Verification

* [x] Eine Probedatei mit `cv2.imread(...)`, `cv2.imwrite(...)` und `from cv2 import imwrite` erzeugt je Stelle einen Fehler (Datei danach löschen)
  **Note:** Probedatei ergab je Stelle einen `TID251`-Fehler, auch bei `import cv2 as c`; zweiter Agent hat es wiederholt.
* [x] `uv run ruff check` und `uv run ruff format --check` laufen ohne Fehler, ohne `noqa` und ohne Ausnahmen
  **Note:** Beide Befehle in 359bf2d ohne Befund.
