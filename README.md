# finn-gewinnt

Darterkennung für eine Steeldart-Scheibe mit 3 USB-Kameras, ohne KI, mit 501 für 1 bis 4 Spieler.

![Live-Anzeige mit 3 erkannten Darts](docs/images/live.png)

Stand: 98,6 % richtige Felder bei 347 Würfen, die auch zum Nachbessern dienten. Die Gegenprobe zum Ziel von 95 % mit neuen Würfen steht aus ([Genauigkeit](docs/genauigkeit.md)).

## So funktioniert es

![Ablauf: einmal kalibrieren, dann je Dart erkennen](docs/brainstorm/erkennungsablauf.png)

Jede Kamera liefert eine Linie entlang des Darts, der Schnittpunkt ist der Einstich:

<img src="docs/brainstorm/achsen-schnittpunkt.png" alt="Drei Dartachsen schneiden sich im Feld D15" width="480">

## Installation unter Windows

Für Windows 10 und 11 (64 Bit) mit 3 USB-Kameras, ohne Python und ohne Adminrechte.

1. Von der [neuesten Version](https://github.com/christianbaumann/finn-gewinnt/releases/latest) `finn-gewinnt-setup.exe` herunterladen. Hält der Browser die Datei zurück, sie behalten.
2. Datei öffnen. Der Installer ist nicht signiert, Windows meldet daher "Der Computer wurde durch Windows geschützt": "Weitere Informationen", dann "Trotzdem ausführen".
3. Kamerazugriff erlauben: Einstellungen > Datenschutz und Sicherheit (Windows 10: Datenschutz) > Kamera: Kamerazugriff und Zugriff für Desktop-Apps.
4. finn-gewinnt über das Symbol auf dem Desktop oder im Startmenü starten. Ein Konsolenfenster und der Browser öffnen sich, weiter mit [Kalibrieren](#kalibrieren). Das Konsolenfenster zu schließen beendet das Programm.

**Smart App Control** (intelligente App-Steuerung, Windows 11) blockiert den Installer ohne "Trotzdem ausführen" und kennt keine Ausnahme für einzelne Programme. Dann hilft nur, sie abzuschalten (Windows-Sicherheit > App- und Browsersteuerung), was den Schutz für alle Programme aufhebt. Ältere Windows-Stände lassen sie danach nicht wieder einschalten ([Microsoft-FAQ](https://support.microsoft.com/de-de/windows/security/threat-malware-protection/smart-app-control-frequently-asked-questions)).

- **Daten:** Kalibrierung, Aufnahmen, Spiele und Spieler liegen in `%LOCALAPPDATA%\finn-gewinnt\data`, das Log daneben in `log` (Pfad in die Adresszeile des Explorers eingeben).
- **Update:** Die Spielseite zeigt die Version und verlinkt eine neuere. finn-gewinnt schließen und den neuen Installer darüber installieren, die Daten bleiben.
- **Deinstallieren:** finn-gewinnt schließen, dann Einstellungen > Apps > Installierte Apps (Windows 10: Apps & Features) > finn-gewinnt. Die Daten bleiben, den Ordner `%LOCALAPPDATA%\finn-gewinnt` bei Bedarf von Hand löschen.

## Start

Aus dem Repo, auch unter macOS. Voraussetzung: [uv](https://docs.astral.sh/uv/), 3 USB-Kameras mit 1280x720 (verwendet: OV9732).

```sh
uv sync
uv run finn-gewinnt start
```

Die Seite läuft auf http://127.0.0.1:8000, Ende mit Strg+C. Ohne Kalibrierung führt sie erst durch das Kalibrieren und zeigt danach die Spielseite.

Ohne Scheibe und Kameras: `uv run finn-gewinnt start --simulate`, ein Klick auf die gezeichnete Scheibe zählt als Dart.

| | macOS | Windows |
|---|---|---|
| uv einrichten | `brew install uv` | `winget install astral-sh.uv`, danach das Terminal neu öffnen |
| Kamerafreigabe | Abfrage beim ersten Zugriff, nachträglich: Systemeinstellungen > Datenschutz & Sicherheit > Kamera > Terminal | Einstellungen > Datenschutz und Sicherheit > Kamera: Kamerazugriff und Zugriff für Desktop-Apps erlauben |

Python lädt `uv` bei Bedarf selbst. Stockt das Bild: `uv run finn-gewinnt measure` zeigt die Bildrate je Kamera, nötig sind 25 fps.

## Kalibrieren

Scheibe leeren, 3 Kameras wählen, "Bilder aufnehmen", je Kamera 4 Drahtkreuzungen am Triple-Ring anklicken (die Seite zeigt, welche), "Speichern". Die gelben Linien müssen auf den Drähten liegen und die Zahlen zur Scheibe passen:

![Kalibrierte Kamera mit Linien und Zahlen](docs/images/kalibrierung.png)

Später geht das auch während des Spiels über "Kalibrierung" auf der Spielseite.

## Spielen

Werfen, Ergebnis prüfen, bei Bedarf korrigieren und "Aufnahme bestätigen" (speichert die Bilder), Darts ziehen.

Für 501 vorher "501 spielen" aufklappen, Spieler und Gewinn-Legs wählen, "Spiel starten". Mit dem Ziehen der Darts wird gewertet und der Nächste ist dran, "Rückgängig" holt die vorige Aufnahme zurück. Am Ende stehen Rangliste und Statistik. Spieler und laufendes Spiel bleiben nach einem Neustart erhalten.

![501 zu viert: Reste, Checkout-Vorschlag und erkannter Dart](docs/images/spiel.png)

Angesagt wird mit einer mitgelieferten künstlichen Stimme ([Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) `bm_george`, Apache-2.0). Für die 180 lassen sich stattdessen echte Aufnahmen wählen ([Ansagen](docs/ansagen.md#echte-aufnahmen-für-die-180)). Details: [Bedienung](docs/bedienung.md).

## Mehr

| Thema | Ort |
|---|---|
| Korrigieren, verrutschte Kamera, alle Befehle, Testwürfe | [docs/bedienung.md](docs/bedienung.md) |
| Ansagen erzeugen, aufnehmen, ersetzen | [docs/ansagen.md](docs/ansagen.md) |
| Messverfahren und Ergebnisse | [docs/genauigkeit.md](docs/genauigkeit.md) |
| Konzept | [docs/brainstorm/index.html](docs/brainstorm/index.html) |
| iPad, Android, iPhone: was geht | [docs/plattformen.md](docs/plattformen.md) |
| Offene Punkte | [backlog.md](backlog.md) |

## Entwicklung

```sh
uv run playwright install chromium   # einmalig, sonst wird der Browsertest übersprungen
uv run pytest
uv run ruff check
uv run ruff format --check
```

GitHub Actions führt bei Push auf Feature-Branches und in PRs nach `main` alle Tests unter Windows aus. Bei Push auf Feature-Branches baut es außerdem den Windows-Installer `finn-gewinnt-setup.exe` und prüft ihn.

Release: Version in `pyproject.toml` setzen, `uv lock`, nach dem Merge den Tag `v<Version>` pushen. GitHub Actions baut, prüft und veröffentlicht den Installer; weicht der Tag von der Version ab, bricht der Lauf ab.

## Lizenz

[MIT](LICENSE)
