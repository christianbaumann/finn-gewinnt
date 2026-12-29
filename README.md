# finn-gewinnt

Darterkennung für eine Steeldart-Scheibe mit 3 USB-Kameras, ohne KI. Stand: Aufnahme und Wiedergabe der Kamerabilder, noch keine Erkennung.

Konzept: [docs/brainstorm/index.html](docs/brainstorm/index.html)

## Einrichtung

Voraussetzung: [uv](https://docs.astral.sh/uv/), 3 USB-Kameras mit 1280x720.

```sh
uv sync
```

macOS fragt beim ersten Zugriff nach der Kamerafreigabe für das Terminal. Nachträglich: Systemeinstellungen > Datenschutz & Sicherheit > Kamera.

## Befehle

```sh
uv run finn-gewinnt cameras                    # Kameras mit Index auflisten
uv run finn-gewinnt measure --seconds 30       # Bildrate, Aussetzer, Zeitversatz
uv run finn-gewinnt snapshot --label empty     # Bildsatz nach data/<Zeit>/
uv run finn-gewinnt snapshot --label darts --out data/<Zeit>
```

`measure` und `snapshot` nehmen die USB-Kameras. Andere Auswahl: `--cameras 0 1 2`.

`measure` endet mit Fehlercode, wenn eine Kamera unter 25 fps liefert oder länger als 1 s ausfällt.

Die Namen `cam1` bis `cam3` folgen dem Index. Der Index kann wechseln, z. B. nach Umstecken. Zwischen `empty` und `darts` nichts umstecken, sonst passen die Paare nicht.

`data/` enthält Rohbilder und ist nicht in Git.

## Entwicklung

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
```
