---
datetime: 2027-01-02T10:57:35+01:00
author: Christian Baumann
tags: [darts, live, kamera]
---

# Ausgefallene Kamera neu verbinden

## Ziel

Fällt in `live` eine Kamera aus, läuft die Erkennung mit den übrigen weiter und die Kamera kommt ohne Neustart zurück.

**Nicht dabei:** Ursache der Ausfälle, automatisches Neukalibrieren, automatische Suche auf der Seite "Keine Kameras" beim Start.

## Ausgangslage

![Heute](heute.png)

| Ausfall | Heute | Beleg |
|---|---|---|
| Gerät weg | `_Reader` liest endlos dasselbe `VideoCapture`, `LiveCameras.read()` wirft nach 2 s, alle 3 Kameras stehen | `src/finn_gewinnt/cameras/live.py` |
| Bild nur schwarz | `Scene.black` schließt die Kamera aus, sie wird nie neu geöffnet | [Schwarze Kamera melden](../2026-12-31-schwarze-kamera/design.md), dort war das Neuöffnen ausgeklammert |

Beide Fälle hat der Nutzer erlebt oder kann sie nicht unterscheiden.

## Ablauf

![Neu verbinden](ablauf.png)

Wieder gewertet wird die Kamera wie heute ab der nächsten leeren Scheibe.

## Berührte Stellen

| Stelle | Änderung |
|---|---|
| `cameras/live.py` | Ausfall erkennen, Schwarzbild liefern, suchen, `_Reader` tauschen |
| `cli.py` (`_play`) | Prüffunktion (Bild gegen Kalibrierung) nach der Zuordnung übergeben, neue unique ID übernehmen |
| `web/session.py`, `web/server.py` | geänderte unique ID in `camera_ids` |
| `web/static/live.js` | Balkentext |
| `docs/bedienung.md` | Abschnitt "Neustart, verrutschte und schwarze Kamera" |

## Schnittstellen

```python
LiveCameras.survive_loss()        # Schwarzbild statt CameraReadError
LiveCameras.reconnect(            # schließt survive_loss ein
    ids: Mapping[str, str],                   # Name -> unique ID der offenen Kameras
    accepts: Callable[[str, ndarray], bool],  # Bild passt zur Kalibrierung?
    found: Callable[[str, str], None],        # Name, neue unique ID
)
LiveSession.set_camera_id(name, unique_id)
```

`serve_live` reicht `set_camera_id` an `cli` weiter. `accepts` liest die Kalibrierung je Versuch neu aus `data/`, sonst gälten nach einer Neukalibrierung die alten Bilder.

## Reihenfolge

1. **Spike am echten Gerät:** Kamera abziehen, neu auflisten und öffnen, während zwei streamen.
2. `LiveCameras`: Ausfall liefert Schwarzbild statt Fehler.
3. Neu verbinden mit Bildprüfung.
4. Balkentext und Doku.

Tests mit Fake-Capture (`capture_factory`), ohne Kameras. Nach Änderungen an `cameras/` Handtest am Windows-Rechner ([Auslieferung](../../../.claude/rules/delivery-workflow.md)).

## Offene Risiken

| Risiko | Stand |
|---|---|
| macOS: laufender Prozess sieht die neu angesteckte Kamera nicht | `cv2_enumerate_cameras` stößt den RunLoop an, ob das aus einem Nebenthread reicht, ist unbelegt ([Bericht](https://kaweah.freedombox.rocks/kiwix/stackoverflow.com_en_all_2023-11/questions/49825228/avcapturedevice-list-doesn-t-refresh-after-usb-camera-connected-disconnected)) |
| Windows: DirectShow hängt beim Abziehen | keine belastbare Quelle, nur der Titel eines [FFmpeg-Tickets](https://lists.ffmpeg.org/pipermail/ffmpeg-trac/2012-December/011170.html) |
| Neuöffnen behebt den Schwarz-Fall nicht | Ursache offen, nicht auf Abruf auslösbar |

## Key Decisions

### Nur die ausgefallene Kamera neu öffnen

- **Decision:** Die ausgefallene Kamera wird allein neu geöffnet, die anderen streamen weiter.
- **Reason:** Spiel und laufende Aufnahme bleiben, wirkt bei `live` und `start`.
- **Trade-offs:** Verworfen: alle 3 schließen und den Startablauf wiederholen (Pause für alle), Server neu starten (Aufnahme weg, nur `start`). Scheitert der Spike, wird es "alle 3 schließen".

### Ausfall: 2 s ohne Bild oder 5 s nur schwarz

- **Decision:** Beides startet das Neuverbinden. Bei Schwarz wird das Gerät vorher freigegeben.
- **Reason:** Beide Fälle enden sonst im Neustart.
- **Trade-offs:** Nur "kein Bild" verworfen, der belegte Schwarz-Fall bliebe.

### Suche alle 5 s in eigenem Thread, ohne Limit

- **Decision:** Wiederholen, bis die Kamera zurück ist.
- **Reason:** Auflisten und Anlauf dauern Sekunden und dürfen die Auswertung nicht anhalten.
- **Trade-offs:** Knopf in der Oberfläche verworfen, dafür müsste man zum Rechner.

### Ausfall in `LiveCameras`, als Schwarzbild

- **Decision:** `LiveCameras` liefert für die ausgefallene Kamera Schwarzbilder statt `CameraReadError` und tauscht den `_Reader`.
- **Reason:** Der vorhandene Weg `Scene.black` übernimmt Ausschluss, Balken, Ansage, Log und Wiederaufnahme. `LiveSession` kennt nur `FrameSource`, keine Geräte.
- **Trade-offs:** Abgezogen und schwarz sind in der Meldung nicht unterscheidbar.

### Neu verbinden nur mit Prüffunktion

- **Decision:** Ohne `survive_loss` oder `reconnect` verhält sich `LiveCameras` wie heute. `live` ruft sie auf, `measure`, `snapshot` und die Kalibrierung nicht.
- **Reason:** `measure` soll Aussetzer zeigen, die Kalibrierung keine Schwarzbilder speichern.
- **Trade-offs:** Zwei Verhalten in einer Klasse.

### Kamera immer per Bild erkennen

- **Decision:** Kandidaten sind die nicht geöffneten USB-Kameras. Angenommen wird nur, wessen Bild zur Kalibrierung passt (`align`).
- **Reason:** Die unique ID hängt am USB-Anschluss, der Index verschiebt sich beim Abziehen.
- **Trade-offs:** Eine verdrehte oder verdeckte Kamera bleibt draußen, bis sie wieder passt oder von Hand neu kalibriert wird. Ungeprüft übernehmen verworfen: falsche Treffer.

### Neue unique ID wird übernommen

- **Decision:** Nach Wechsel des Anschlusses wird die ID wie beim Start gespeichert und in der laufenden Sitzung geführt.
- **Reason:** Aufnahmen und Log nennen sonst das falsche Gerät.
- **Trade-offs:** `LiveSession` muss eine Änderung der ID erfahren.

### Meldung

- **Decision:** Balken "cam1 ist ausgefallen und zählt nicht, wird neu verbunden." Die Ansagen "is black" und "is back" bleiben.
- **Reason:** Der Nutzer muss nichts tun.
- **Trade-offs:** "black" passt beim Abziehen nur ungefähr, neue MP3 lohnen nicht.

### Alle Kameras weg

- **Decision:** Gleicher Weg je Kamera, die Spielseite bleibt.
- **Reason:** Aufnahme und Spiel bleiben erhalten.
- **Trade-offs:** Kein Wechsel auf "Keine Kameras".

### Hängendes Gerät aufgeben

- **Decision:** Auf einen in `read()` hängenden Thread wird nicht gewartet.
- **Reason:** Sonst blockiert die Auswertung.
- **Trade-offs:** Der Daemon-Thread und sein Gerät bleiben bis Programmende.
