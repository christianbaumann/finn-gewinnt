# Auslieferung

## Branches and pull requests

- Trunk: `main`. Task- und Design-Dateien unter `.agents/changes/` liegen nur dort und werden im Haupt-Checkout bearbeitet
- Je Änderungsordner `<change>`: Feature-Branch `<change>` von `main`, Worktree `.agents/worktrees/<change>`
- Je Task: Branch `task/<change>-<id>` vom Feature-Branch, Worktree `.agents/worktrees/<change>-<id>`. Der Branch gilt als Reservierung
- Task-Branch vor dem Merge auf den Feature-Branch rebasen, dann `merge --ff-only`
- Sind alle Tasks fertig: `main` in den Feature-Branch mergen, PR nach `main`

## Gates

Am Mac läuft, was er prüfen kann. GitHub Actions (`.github/workflows/windows.yml`) führt die ganze Suite samt Browsertest unter Windows aus: bei Push auf Feature-Branches (`20*`) und in PRs nach `main`. Von Hand auch nur einzelne Testdateien: `gh workflow run windows.yml --ref <branch> -f tests="tests/test_browser.py"`, ohne `-f` die ganze Suite.

- Ganze Suite möglichst vermeiden, am Mac wie in GitHub Actions: nur die Tests laufen lassen, die für die Änderung relevant sind (Testdateien der geänderten Module und ihrer Aufrufer), z. B. `uv run pytest tests/test_game.py`, unter Windows mit `-f tests="..."`. Ausnahme: der Windows-Lauf vor dem Merge nach `main`
- Je Task, im Task-Worktree: relevante Tests, `uv run ruff check`, `uv run ruff format --check`, dazu Prüfung durch einen zweiten Agenten
- Vor dem PR dasselbe im Feature-Worktree für alles, was der Branch berührt, Ergebnis in die PR-Beschreibung
- Den Feature-Branch nach jedem Task-Merge pushen
- Vor dem Merge nach `main` muss der Windows-Lauf grün sein, mit `gh run list` prüfen
- Windows-Rechner des Nutzers bei Bedarf (`uv run pytest`), etwa wenn ein Fehler nur dort auftritt
- Nach Änderungen an `cameras/` oder einem OpenCV-Update Handtest am Windows-Rechner mit Kameras: `cameras`, `measure`, kurz `live`
- `data/` liegt nicht in Git: im Worktree den Pfad zum Haupt-Checkout übergeben

## Merge

Den PR nach `main` mergt der Nutzer.
