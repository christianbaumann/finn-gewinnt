# Auslieferung

## Branches and pull requests

- Trunk: `main`. Task- und Design-Dateien unter `.agents/changes/` liegen nur dort und werden im Haupt-Checkout bearbeitet
- Je Änderungsordner `<change>`: Feature-Branch `<change>` von `main`, Worktree `.agents/worktrees/<change>`
- Je Task: Branch `task/<change>-<id>` vom Feature-Branch, Worktree `.agents/worktrees/<change>-<id>`. Der Branch gilt als Reservierung
- Task-Branch vor dem Merge auf den Feature-Branch rebasen, dann `merge --ff-only`
- Sind alle Tasks fertig: `main` in den Feature-Branch mergen, PR nach `main`

## Gates

Es gibt keine CI, alles läuft lokal.

- Je Task, im Task-Worktree: `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, dazu Prüfung durch einen zweiten Agenten
- Vor dem PR dasselbe im Feature-Worktree, Ergebnis in die PR-Beschreibung
- `data/` liegt nicht in Git: im Worktree den Pfad zum Haupt-Checkout übergeben

## Merge

Den PR nach `main` mergt der Nutzer.
