---
datetime: 2026-12-30T18:59:27+01:00
author: Christian Baumann
tags: [windows, ci, github-actions, tests, ruff]
---

# Windows-Prüfung vor dem Merge

## Ziel

Änderungen laufen auch künftig unter Windows, Fehler fallen vor dem Merge nach `main` auf. Was der Mac prüfen kann, prüft er lokal. GitHub übernimmt nur den Rest.

**Nicht dabei:** macOS oder Linux auf GitHub, `.exe`, Kameratests ohne echte Kameras.

## Ausgangslage

| Befund | Folge |
|---|---|
| Windows läuft seit [Task 08](../2026-12-29-dart-detection/tasks/08-windows-support.md), aber nichts prüft es bei neuen Änderungen | Fehler zeigen sich erst beim Nutzer |
| [delivery-workflow.md](../../../.claude/rules/delivery-workflow.md) verlangt lokal nur die relevanten Tests | Die ganze Suite läuft derzeit nirgends verbindlich |
| `cv2.imread` und `cv2.imwrite` scheitern unter Windows an Umlauten im Pfad, `image_file.py` umgeht das | Ein neuer direkter Aufruf fiele am Mac nicht auf |
| Das Repo ist öffentlich | Standard-Runner kosten nichts, ein eigener Runner wäre ein Risiko |

## Wer prüft was

Der Weg einer Änderung bis `main`:

```mermaid
flowchart LR
    T["Task-Branch<br/>task/*"] -->|"Mac: relevante Tests, Ruff"| F["Feature-Branch<br/>20*"]
    F -->|"Push: GitHub, ganze Suite auf Windows"| P["PR nach main"]
    P -->|"GitHub grün, Nutzer mergt"| M[main]
```

| Prüfung | Ort | Wann |
|---|---|---|
| Relevante Tests, `ruff check`, `ruff format --check` | Mac | je Task und vor dem PR |
| Ganze Testsuite samt Browsertest | GitHub, Windows | Push auf Feature-Branch, PR nach `main`, Start von Hand |
| `uv run pytest` | Windows-Rechner des Nutzers | bei Bedarf, etwa wenn ein Fehler nur dort auftritt |
| `cameras`, `measure`, kurz `live` | Windows-Rechner mit Kameras | nach Änderungen an `cameras/` oder einem OpenCV-Update |

Der Vergleich mit `data/turns` bleibt Handarbeit, da `data/` nicht in Git liegt.

## Umsetzung

```text
.github/workflows/windows.yml        # neu
pyproject.toml                       # TID251 für cv2.imread und cv2.imwrite
.claude/rules/delivery-workflow.md   # "keine CI" ersetzen, Regeln aus der Tabelle oben
README.md                            # ein Satz zum Windows-Lauf
```

Ablauf in `windows.yml`:

```text
on: push auf "20*", pull_request nach main, workflow_dispatch
windows-latest, Python 3.13
  uv sync --locked
  playwright install chromium
  pytest -rs
```

- Nur Leserechte (`contents: read`), Zeitlimit für den Lauf, Actions auf einen Commit festgelegt
- Ein neuer Push bricht den älteren Lauf desselben Branches ab
- `workflow_dispatch` geht erst, wenn der Workflow auf `main` liegt
- Laufende Feature-Branches prüft der Push-Auslöser erst, nachdem sie `main` samt Workflow übernommen haben

## Key Decisions

### GitHub Actions nur für Windows

- **Decision:** Ein Workflow auf `windows-latest`, bei Push auf Feature-Branches und in PRs nach `main`.
- **Reason:** Windows ist das Einzige, was der Mac nicht prüfen kann. Fehler zeigen sich kurz nach dem Merge eines Tasks.
- **Trade-offs:** Ohne lokalen Lauf bleibt ein reiner macOS-Fehler unbemerkt. Verworfen: macOS zusätzlich (wiederholt lokale Tests), nur in PRs (zu spät), auch `task/*` (viele Läufe für Zwischenstände).

### Windows-Rechner nur bei Bedarf

- **Decision:** GitHub ist der Standard, der eigene Rechner ergänzt für Fehlersuche und Kameras.
- **Reason:** GitHub läuft ohne Zutun, hat aber keine Kameras.
- **Trade-offs:** Der Handtest hängt an einer Regel und kann vergessen werden. Verworfen: eigener Rechner als GitHub-Runner, da im öffentlichen Repo fremde PRs Code darauf ausführen könnten.

### Kein `act`

- **Decision:** `act` wird nicht verwendet.
- **Reason:** Es startet Jobs in Docker, auf dem Mac also unter Linux. Windows-Jobs laufen nur direkt auf einem Windows-Host ([Doku](https://nektosact.com/usage/runners.html)). Am Mac brächte es nichts über `uv run pytest` hinaus.
- **Trade-offs:** Den Workflow selbst prüft erst der erste Lauf auf GitHub.

### Ganze Testsuite auf GitHub, Ruff nur lokal

- **Decision:** GitHub führt alle Tests aus, samt Browsertest mit installiertem Chromium. Ruff läuft nur am Mac.
- **Reason:** Es ist die einzige Stelle, an der die ganze Suite läuft. Ohne Chromium würde der Browsertest still übersprungen. Das Ergebnis von Ruff hängt nicht vom System ab.
- **Trade-offs:** Vergessene Ruff-Läufe fallen auf GitHub nicht auf.

### Eine Python-Version

- **Decision:** Python 3.13.
- **Reason:** Neueste Version, die `pyproject.toml` erlaubt.
- **Trade-offs:** Fehler nur unter 3.11 oder 3.12 bleiben unbemerkt. Alle drei Versionen bräuchten die dreifache Laufzeit.

### Grüner Lauf als Regel, nicht als Sperre

- **Decision:** Vor dem Merge nach `main` muss der Windows-Lauf grün sein. Der Agent prüft das mit `gh run list`, GitHub erzwingt es nicht.
- **Reason:** Task- und Design-Dateien werden direkt auf `main` committet, eine Sperre kann das blockieren.
- **Trade-offs:** Ein roter Stand lässt sich versehentlich mergen.

### Linter-Regel gegen `cv2.imread` und `cv2.imwrite`

- **Decision:** Ruff-Regel `TID251` verbietet beide im ganzen Projekt, die Meldung verweist auf `image_file.py`.
- **Reason:** Findet den Fehler am Mac, bevor er unter Windows auftritt. An einer Probedatei geprüft, auch für `from cv2 import imwrite`.
- **Trade-offs:** Keine Ausnahmen nötig: `image_file.py` nutzt `imdecode` und `imencode`.

## Abnahme

- Der Windows-Lauf ist im PR dieser Änderung grün, der Browsertest nicht übersprungen
- Ein Push auf `task/*` startet keinen Lauf
- Ein direkter Aufruf von `cv2.imread` oder `cv2.imwrite` lässt `ruff check` scheitern
