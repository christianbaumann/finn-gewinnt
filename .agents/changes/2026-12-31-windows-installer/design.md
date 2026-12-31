---
datetime: 2026-12-31T10:19:27+01:00
author: Christian Baumann
tags: [darts, windows, installer, release]
---

# Windows-Installer

## Ziel

Windows-Nutzer ohne Python und ohne Repo lädt eine Datei, installiert, spielt. Installer und Meldungen deutsch, die Weboberfläche ist es schon. Zielgruppe: Bekannte und Verein, später öffentlich möglich.

**Nicht dabei:** Mac-Paket, eigenes Programmfenster, automatisches Update, übersetzte Kommandozeilenhilfe.

**Voraussetzung:** [Eine Oberfläche](../2026-12-31-one-ui/design.md) ist fertig (`start`, `--simulate`, `/api/mode`).

## Ablauf

```mermaid
flowchart LR
    subgraph CI["GitHub Actions, Windows"]
        T["Tag v*"] --> B["Python + Pakete + Icon"] --> I["Inno Setup"] --> P["installieren, Simulation prüfen"]
    end
    P --> R["GitHub Release"]
    R --> S["finn-gewinnt-setup.exe"]
    S --> D["Desktop / Startmenü"]
    D --> K["Konsole + Browser"]
```

```text
%LOCALAPPDATA%\
├── Programs\finn-gewinnt\   # Python, Lib\site-packages, Lizenzen; Update ersetzt alles
└── finn-gewinnt\            # bleibt beim Update und Deinstallieren
    ├── data\                # Kalibrierung, Aufnahmen, Spiele, Spieler
    └── log\
```

## Start der installierten App

```text
Verknüpfung: python.exe -I -m finn_gewinnt.desktop
  chdir %LOCALAPPDATA%\finn-gewinnt, setzt FINN_GEWINNT_INSTALLED=1
  antwortet 127.0.0.1:8000/api/mode?  -> Browser öffnen, Ende
  Port anders belegt?                 -> Fehler
  sonst: Log öffnen, cli start, Browser öffnen
  Fehler: deutsche Meldung, Enter schließt das Fenster; Details ins Log
```

Fenster schließen beendet das Programm.

## Key Decisions

### Eingebettetes Python mit Inno Setup

- **Decision:** [Windows embeddable package](https://docs.python.org/3/using/windows.html#the-embeddable-package), Abhängigkeiten aus `uv.lock` und das Projekt als Wheel in `Lib\site-packages`, verpackt mit [Inno Setup](https://jrsoftware.org/isinfo.php).
- **Reason:** Unverändertes, von der PSF signiertes `python.exe`, weniger Virenalarme als bei selbst gebauten `.exe`.
- **Trade-offs:** Eigenes Build-Skript, keine `finn-gewinnt.exe`. Verworfen: PyInstaller, Einzel-`.exe`, Nuitka, MSIX (braucht Signatur).

### Python 3.14

- **Decision:** Neueste 3.14 mit Windows-Paketen, fest mit Prüfsumme. `requires-python` auf `<3.15`, der Windows-Lauf testet mit 3.14.
- **Reason:** Sicherheitsfixes als Paket. [3.13.17 war die letzte 3.13 mit Windows-Paketen](https://www.python.org/downloads/release/python-31317/).
- **Trade-offs:** Abhängigkeiten unter 3.14 noch ungeprüft. Auch 3.14 bekommt Pakete nur befristet ([PEP 745](https://peps.python.org/pep-0745/)). Verworfen: 3.13.17, python-build-standalone (nicht von der PSF signiert).

### Konsole und Standardbrowser

- **Decision:** Konsolenfenster für Status und Fehler, der Browser öffnet sich selbst. Eigener Einstieg `finn_gewinnt/desktop.py`.
- **Reason:** Kaum neuer Code, Fehler sichtbar. CLI aus dem Repo bleibt unverändert.
- **Trade-offs:** Sieht technisch aus. Verworfen: eigenes Fenster (`pywebview`), Symbol neben der Uhr.

### Installation je Nutzer

- **Decision:** `%LOCALAPPDATA%\Programs\finn-gewinnt`, ohne Adminrechte, Verknüpfungen mit eigenem Icon.
- **Reason:** Keine Rückfrage nach Rechten.
- **Trade-offs:** Jeder Windows-Nutzer installiert selbst.

### Fester Datenordner

- **Decision:** Installiert `%LOCALAPPDATA%\finn-gewinnt\data`, aus dem Repo weiter `./data`. `desktop.py` wechselt per `chdir` dorthin.
- **Reason:** `cli.py` nutzt relative `data/`-Pfade und bleibt unverändert.
- **Trade-offs:** Für Nutzer versteckt. Verworfen: Ordner als Parameter durch `cli.py`, `Dokumente` (oft in OneDrive).

### Release über GitHub

- **Decision:** Tag `v<Version aus pyproject.toml>` baut und veröffentlicht im [öffentlichen Repo](https://github.com/christianbaumann/finn-gewinnt/releases).
- **Reason:** Am Mac nicht baubar, der Windows-Lauf existiert.
- **Trade-offs:** Kein Bau von Hand am Windows-Rechner.

### Erst unsigniert, dann SignPath

- **Decision:** Erstes Release ohne Signatur, mit deutscher Anleitung in der README. Danach [SignPath Foundation](https://signpath.org/terms) beantragen.
- **Reason:** Kostenlos. [Microsofts Signierdienst](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart) nimmt keine Einzelpersonen aus der EU.
- **Trade-offs:** Warnung "Weitere Informationen > Trotzdem ausführen". Smart App Control (Windows 11) blockiert ohne Ausweg. Unsignierte Bibliotheken aus den Wheels könnten dort auch nach der Signatur blockiert werden (ungeprüft).

### Lizenz MIT

- **Decision:** `LICENSE` mit MIT, vom Nutzer bestätigt. Lizenztexte der Bibliotheken liegen dem Paket bei.
- **Reason:** SignPath verlangt eine Open-Source-Lizenz.
- **Trade-offs:** Jeder darf den Code weiterverwenden. Verworfen: Apache-2.0, keine Lizenz.

### Hinweis auf neue Version

- **Decision:** Die installierte App zeigt auf der Spielseite Version und, bei neuerem Release, einen Link. `GET /api/version` fragt GitHub nur, wenn `FINN_GEWINNT_INSTALLED` gesetzt ist. Aktualisiert wird durch Installieren darüber.
- **Reason:** Nutzer erfahren von Updates ohne Auto-Update.
- **Trade-offs:** Anfrage an GitHub (IP sichtbar). Ohne Netz kein Hinweis, keine Meldung.

### Erste Version 0.1.0

- **Decision:** `0.1.0`, bis die Gegenprobe mit neuen Würfen (Ziel 95 %) bestanden ist.
- **Reason:** Stand der [Genauigkeit](../../../docs/genauigkeit.md) offen.
- **Trade-offs:** Verworfen: `1.0.0`, Datumsversion.

### Icon: Objektiv = Scheibe

- **Decision:** Kameragehäuse, dessen Objektiv eine vereinfachte Scheibe ist. [icon.svg](icon.svg) (8 Sektoren, kleines Objektiv, heller Gehäuserand), daraus `.ico` für Installer und Verknüpfungen sowie Favicon.
- **Reason:** Sagt "Darts, automatisch erkannt" in einer Form.
- **Trade-offs:** Bei 16 px ist die Scheibe nur ein Punkt. Verworfen auch: größeres Objektiv, Ringe ohne Sektoren. Verworfen: Scheibe mit Dart, drei Achsen, Buchstabe, Kamera neben der Scheibe.

## Prüfung

| Wo | Was |
|---|---|
| Tests | `desktop.py`: zweite Instanz, belegter Port, Datenordner, Fehler; Versionsvergleich |
| CI | still installieren, installierte App mit `--simulate` starten, `/api/mode` und Spielseite abfragen |
| Von Hand | Windows-Rechner ohne Python: SmartScreen, Kalibrieren, Spielen mit Kameras, Update, Deinstallieren |

Risiko: Fehlende Laufzeit-DLLs fallen im CI nicht auf (Runner hat sie), erst beim Handtest.
