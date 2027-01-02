# Übergabe

Phase: implement.

## Nächste Schritte

1. Nutzer: Spike am Windows-Rechner, Anleitung im Docstring von `tools/reconnect_spike.py` (Branch `origin/task/2027-01-02-camera-reconnect-01`).
2. Ergebnis in `spike.md`, Task 01 abschließen (Rebase, `/verify` liegt vor, Merge in den Feature-Branch).
3. Task 03 (Notizen dort beachten).

## Blockiert

| Task | Warum | Was hilft |
|---|---|---|
| 01 | braucht Abziehen und Anstecken am Gerät | Ordner `data/reconnect-spike/<Zeit>/`, Zeitpunkte, ob `neu-*.png` die richtige Kamera zeigt |

Offen außerdem: Handtest zu Task 02.

Task-Branch und Worktree `2027-01-02-camera-reconnect-01` bleiben bestehen. Der Haupt-Checkout stand beim Schreiben nicht auf `main`; Commit über temporären Worktree, vom Nutzer erlaubt.
