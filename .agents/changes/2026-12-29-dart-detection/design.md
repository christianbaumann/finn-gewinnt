---
datetime: 2026-12-29T17:01:02+01:00
author: Christian Baumann
tags: [darts, computer-vision, opencv, calibration, live-view]
---

# Darterkennung mit 3 Kameras, ohne KI

## Ziel

Drei USB-Kameras beobachten eine Steeldart-Scheibe. Die Software erkennt, wo jeder Dart steckt, berechnet die Punkte und zeigt sie live im Browser.

**Version 1 kann:**

- 3 Kameras in variabler Position einrichten und kalibrieren
- bis zu 3 Darts pro Aufnahme erkennen
- Feld und Punkte pro Dart, Summe und Kamerabilder anzeigen
- Treffer von Hand ergänzen oder korrigieren

**Nicht geplant:** Spielregeln, Spielerverwaltung, Statistik, Schnittstelle zu anderer Software.

**Fertig, wenn:** mindestens 95 % richtige Felder bei 100 Testwürfen, Ergebnis unter 1 s nach dem Einstich.

## Ausgangslage

Geprüft am 2026-12-29 auf dem Mac:

| Befund | Folge |
|---|---|
| 3 baugleiche Kameras, maximal 1280x720. macOS meldet 30 fps (`420v`) oder 10 fps (`yuvs`) | 1280x720 mit 30 fps ist die Basis |
| Gleicher Name, gleiche Seriennummer, Index wechselt zwischen Zugriffen | Index taugt nicht zur Zuordnung |
| Der vordere Teil des Double-Rings fehlt in jedem Bild, je Kamera ein anderer | Nicht jede Kamera sieht jede Spitze |
| Testwurf (Bull, 25, D15) per Auge richtig abgelesen. Eine Kamera konnte keinen Dart allein sicher zuordnen | Kameras müssen sich ergänzen |
| Raum- und Tageslicht, bewegter Hintergrund im Bild | Nur den Scheibenbereich auswerten |

Der gleichzeitige Betrieb aller 3 Kameras ist noch nicht getestet.

## Ablauf

Die Kalibrierung läuft einmal nach dem Aufstellen, die Erkennung bei jedem Dart:

![Kalibrierung und Erkennungsschritte pro Dart](../../../docs/brainstorm/erkennungsablauf.png)

- **Nur der neue Dart zählt:** Verglichen wird mit dem Bild vor dem Einstich. Bereits steckende Darts fallen dadurch weg. Stößt der neue einen alten an, zählt dessen Bewegung nicht (siehe [Steckende Darts abziehen](#steckende-darts-abziehen)).
- **Tageslicht:** Das Vergleichsbild wird laufend aktualisiert, solange die Szene ruhig ist.
- **Ende der Aufnahme:** Sind alle Darts gezogen, beginnt die nächste.

### Einstichpunkt

Jede Kamera liefert die Dartachse als Linie auf der Scheibenebene. Die Linien schneiden sich im Einstichpunkt:

![Drei Kameralinien schneiden sich in D15](../../../docs/brainstorm/achsen-schnittpunkt.png)

Nötig sind mindestens 2 brauchbare Linien. Eine Kamera hilft auch dann, wenn sie den Schaft sieht, aber nicht die Spitze.

### Kalibrierung

Pro Kamera klickt man 4 Punkte im Bild an, jeweils am **äußeren Rand des Triple-Rings**: Draht 20/1, 6/10, 3/19 und 11/14.

![Die 4 Punkte im Kamerabild](kalibrierpunkte.png)

Daraus folgt die Umrechnung von Pixel in mm und die Lage der 20. Die Feinanpassung an die Drähte gleicht Klickfehler aus.

## Live-Anzeige

Entwurf mit Beispielwerten:

![Scheibe, Trefferliste und 3 Kamerabilder](../../../docs/brainstorm/live-anzeige.png)

Zur Spalte "Sicherheit" siehe [Sicherheit eines Treffers](#sicherheit-eines-treffers).

## Erste Messung

2026-12-29: 175 von 191 Würfen richtig (91,6 %), höchstens 0,50 s. Details in der [README](../../../README.md#ergebnis-2026-12-29).

| Kameras mit Dartachse | Falsch |
|---|---|
| 3 | 1 von 148 |
| 2 oder keine | 15 von 43 |

Die dritte Kamera fällt vor allem aus, weil nur Änderungen innerhalb der Scheibe zählen:

```text
heute:  Änderung in der Scheibe >= 250 px ?  -> nein: Kamera wird nicht ausgewertet
                                             -> Bild auf die Scheibe gekürzt, Fehler nicht nachstellbar
neu:    Änderung in einer Kamera meldet den Dart
        -> alle nicht verrutschten Kameras werden ausgewertet, volles Bild gespeichert
```

## Weitere Messungen

Alle am 2026-12-29, jeweils mit neuen Würfen und dem damaligen Stand:

| Ordner | Richtig | Danach geändert |
|---|---|---|
| `data/turns` | 175/191 (91,6 %) | alle Kameras auswerten |
| `data/turns-check` | 64/70 (91,4 %) | Suche neben der Wertung, parallele Linien |
| `data/turns-check2` | 76/86 (88,4 %) | steckende Darts abziehen, Suche über den Scheibenrand |

Hauptursache in allen 347 Würfen ist der dritte Dart: 14 % falsch, beim ersten 1 %. Alte Darts bewegen sich mit oder verdecken den neuen.

```text
Änderung  =  vorher / nachher verschieden
             MINUS  Pixel, auf denen vorher schon ein Dart war   (vorher / leere Scheibe verschieden)

Suche     =  1. bis 186 mm (Wertung)
             2. ganze Scheibe
             3. bis 10 px über den Scheibenrand
             die nächste Stufe nur, wenn die vorige nichts findet
```

An den gespeicherten Würfen neu gerechnet (dieselben, an denen ausgewählt wurde):

| Variante | Richtig | Dart 3 falsch | Falsch "sicher" |
|---|---|---|---|
| bisher | 326/347 (93,9 %) | 15 | 3 |
| Suche über den Rand | 329/347 (94,8 %) | 12 | 3 |
| dazu steckende Darts abziehen | 333/347 (96,0 %) | 8 | 0 |

## Struktur

![Datenfluss von cameras über vision und domain zu web](../../../docs/brainstorm/struktur.png)

```text
src/finn_gewinnt/
├── domain/
│   ├── board.py         # Maße, Feld und Punkte aus Position in mm
│   └── turn.py          # Aufnahme: Darts, Summe, Korrektur
├── vision/
│   ├── calibration.py   # 4 Klicks, Feinanpassung, Bewegungsprüfung
│   ├── dart_axis.py     # Differenzbild zu Dartachse
│   ├── locate.py        # Achsen zu Einstichpunkt
│   └── scene.py         # ruhig, neuer Dart, Darts gezogen
├── cameras/
│   ├── live.py          # 3 USB-Kameras über OpenCV
│   └── replay.py        # gespeicherte Bilder
├── web/                 # FastAPI, HTML/JS
├── storage.py           # Kalibrierung und Würfe
└── cli.py               # Startbefehle
tests/
```

`domain` hängt von keinem anderen Paket ab. Live-Kameras und Wiedergabe sind austauschbar, damit die Erkennung ohne Hardware testbar ist.

### Schnittstellen

```python
class FrameSource(Protocol):                  # live.py und replay.py
    def read(self) -> FrameSet: ...           # je 1 Bild von 3 Kameras

def score_at(p: BoardPoint) -> Score: ...     # (x, y) in mm, z. B. D15 = 30

class Calibration:
    def to_board(self, line: ImageLine) -> BoardLine: ...

def find_dart_axis(before, after, calibration, empty) -> ImageLine | None: ...   # empty: leere Scheibe
def locate(lines: list[BoardLine]) -> Hit | None: ...   # Punkt, Kameras, Sicherheit
```

### Sicherheit eines Treffers

Startwerte, werden an den Testwürfen angepasst:

| Status | Bedingung |
|---|---|
| sicher | 3 Kameras und mindestens 2 mm bis zur Feldgrenze |
| knapp | nur 2 Kameras oder weniger als 2 mm |
| unklar | weniger als 2 Kameras: keine Punkte, Eingabe von Hand |

## Key Decisions

### Erkennung und Live-Anzeige statt Dartspiel

- **Decision:** Version 1 enthält nur Erkennung, Anzeige und Korrektur. Dabei bleibt es auch danach.
- **Reason:** Das größte Risiko ist die Treffergenauigkeit.
- **Trade-offs:** Kein 501, keine Anbindung an vorhandene Dart-Software.

### Klassische Bildverarbeitung

- **Decision:** Differenzbild und Geometrie, keine trainierten Modelle, kein Cloud-Dienst.
- **Reason:** Vorgabe "ohne KI". Jeder Rechenschritt bleibt nachvollziehbar.
- **Trade-offs:** Empfindlicher bei Licht, Schatten und Verdeckung.

### Python, OpenCV, FastAPI, schlichtes HTML/JS

- **Decision:** Ein Python-Prozess wertet die Kameras aus und liefert die Browser-Anzeige.
- **Reason:** Läuft auf Mac und Windows, Bildverarbeitung ist gut testbar.
- **Trade-offs:** Langsamer als C++, das mehr Aufwand kostet. Eine reine Browser-Lösung wäre schwerer testbar.

### Schnittpunkt der Dartachsen

- **Decision:** Der Einstichpunkt entsteht aus den Achsen mehrerer Kameras, nicht aus einer einzelnen Spitze.
- **Reason:** Spitzen sind teils verdeckt oder außerhalb des Bilds.
- **Trade-offs:** Braucht mindestens 2 Kameras. Fast parallele Linien sind ungenau. An echten Bildern noch nicht erprobt.

### Kalibrierung mit 4 Klicks und Feinanpassung

- **Decision:** 4 Punkte am Triple-Ring pro Kamera, danach automatische Feinanpassung.
- **Reason:** Funktioniert bei jeder Kameraposition. Der Triple-Ring ist in allen Bildern vollständig sichtbar.
- **Trade-offs:** 12 Klicks beim Einrichten. Vollautomatisch wäre bequemer, aber anfälliger. Nur Klicks wären zu ungenau.

### Kamera-Zuordnung über Referenzbilder

- **Decision:** Kameras einmal per Vorschaubild wählen, beim Start mit gespeicherten Referenzbildern abgleichen.
- **Reason:** Der Index wechselt, Geräte-IDs sind je Betriebssystem anders aufgebaut.
- **Trade-offs:** Beim Start muss die Scheibe leer sein. Ein unklarer Abgleich erfordert eine Auswahl von Hand.

### Warnung bei verrutschter Kamera

- **Decision:** Bewegung erkennen, warnen, neu kalibrieren lassen.
- **Reason:** Sonst entstehen unbemerkt falsche Punkte.
- **Trade-offs:** Unterbricht die Nutzung. Automatischer Ausgleich ist verworfen.

### Aufnahme endet beim Ziehen der Darts

- **Decision:** Automatisch, wenn alle Darts gezogen sind, zusätzlich per Knopf.
- **Reason:** Kein Gang zum Rechner nach jeder Aufnahme.
- **Trade-offs:** Die Software muss Hände und das Ziehen der Darts sicher von neuen Treffern unterscheiden.

### Handkorrektur für Abpraller und Fehler

- **Decision:** Treffer von Hand ergänzen oder ändern. Darts außerhalb der Wertung zählen 0.
- **Reason:** Abpraller automatisch zu erkennen ist aufwendig und bringt wenig.
- **Trade-offs:** Abpraller erscheinen nicht von selbst.

### Würfe als Testdaten speichern

- **Decision:** Bilder und bestätigtes Ergebnis lokal speichern.
- **Reason:** Genauigkeit wird messbar, Fehler sind ohne Kameras wiederholbar.
- **Trade-offs:** Braucht Speicherplatz.

### Alle nicht verrutschten Kameras auswerten

- **Decision:** Ein neuer Dart wird wie bisher an der Änderung in der Scheibe erkannt, die Achse suchen dann alle nicht verrutschten Kameras. `Shot.changed` enthält diese Kameras, live und Wiedergabe nutzen dieselbe Liste.
- **Reason:** Ein Dart kann in einer Kamera fast ganz außerhalb der Scheibe liegen. An den gespeicherten Würfen: 2 zusätzliche Treffer, kein verlorener.
- **Trade-offs:** Alte Aufnahmen behalten ihre Liste und bleiben bei 175/191. Verworfen: `evaluate` nimmt immer alle Kameras, dann zählten verrutschte mit.

### Aufnahmen mit vollem Bild speichern

- **Decision:** Aufnahmen speichern 1280x720. Der Zuschnitt um Scheibe und Dartpixel entfällt, Kalibrierbilder bleiben zugeschnitten.
- **Reason:** Im Zuschnitt fehlen Darts von Kameras ohne Achse, Fehler lassen sich dann nicht nachstellen.
- **Trade-offs:** Ca. 20 statt 16 MB je Aufnahme. Hintergrund samt Personen ist auf den Bildern, sie bleiben lokal und außerhalb von Git. Verworfen: größerer Rand, volles Bild nur ohne Achse.

### Trefferquote mit `evaluate`

- **Decision:** `evaluate` erkennt bestätigte Aufnahmen neu und vergleicht mit dem bestätigten Feld. `unklar` und übersehene Darts zählen als falsch. Ergänzte Abpraller und gelöschte Treffer zählen nicht; ein erkannter Treffer, der auf "Abpraller" gesetzt wird, zählt als falsch.
- **Reason:** Ziel ist das richtige Feld ohne Korrektur, ein Abpraller ist nicht erkennbar.
- **Trade-offs:** Nach dem Bestätigen geänderte, nicht erneut bestätigte Aufnahmen fehlen in der Quote, ihre Anzahl wird ausgegeben.

### Suche in Stufen

- **Decision:** Zuerst zählt, was in die Wertung reicht (186 mm), dann die ganze Scheibe, zuletzt 10 px über ihren Rand hinaus.
- **Reason:** Darts im Zahlenring und solche, deren Ende im Bild frei neben der Scheibe steht, lieferten keine Achse. Am Rand ragt bewegter Hintergrund hinein, deshalb geht die Wertung vor.
- **Trade-offs:** Ohne Dart in der Wertung kann Hintergrund eine falsche Linie liefern. Verworfen: sofort auf der ganzen Scheibe suchen (verdrängt echte Darts), 25 px (kein Gewinn, mehr Risiko).

### Parallele Linien bis 20 mm Spitzenabstand

- **Decision:** Zwei fast parallele Linien ergeben einen Treffer, wenn ihre Spitzenenden höchstens 20 statt 4 mm auseinander liegen.
- **Reason:** Sieht eine Kamera die Spitze nicht, liegt ihr Linienende weiter hinten.
- **Trade-offs:** Statt "unklar" kann ein falsches Feld erscheinen, höchstens als "knapp".

### Steckende Darts abziehen

- **Decision:** Die Achsensuche bekommt das Bild der leeren Scheibe. Pixel, auf denen vorher schon ein Dart war, zählen nicht als Änderung. Sie werden genau abgezogen, nicht geweitet.
- **Reason:** Angestoßene alte Darts lieferten sonst die Achse, einmal in allen 3 Kameras und damit fälschlich "sicher".
- **Trade-offs:** Verdeckt ein alter Dart den neuen, fehlen dessen Pixel: 7 Würfe werden richtig, 3 falsch. Verworfen: 5 px geweitet (328/347), ganze Flecken verwerfen (höchstens 330/347), erst in `locate` aussortieren.

### Leere Scheibe je Aufnahme speichern

- **Decision:** Jede Aufnahme speichert das verwendete Bild der leeren Scheibe einmal mit. Bei alten Aufnahmen nimmt `evaluate` das Bild vor Dart 1.
- **Reason:** Live und Wiedergabe müssen dasselbe rechnen.
- **Trade-offs:** Ca. 2 bis 3 MB mehr je Aufnahme. Verworfen: immer das Bild vor Dart 1 (falsch, wenn beim Start noch Darts stecken), Kalibrierbild (anderes Licht).

### Gegenprobe mit neuen Würfen

- **Decision:** Nach jeder Änderung an der Erkennung 100 neue Würfe in einen eigenen Ordner, als nächstes `data/turns-check3`. Dazwischen keine Codeänderung, Abbruch bei 6 Fehlern. Bleibt die Quote unter 95 %, folgt eine weitere Runde an der Erkennung.
- **Reason:** Die Quote muss für Würfe gelten, die nicht zum Nachbessern dienten. 30 Würfe sind zu wenig: In `data/turns-check2` standen nach 32 Würfen 97 %, am Ende 88 %.
- **Trade-offs:** Mehr Würfe je Runde. Mit jeder Runde passt sich die Erkennung stärker an die vorhandenen Würfe an. Verworfen: Kameras umstellen und neu kalibrieren, Ziel senken.

### Lichtbedingungen nicht dokumentieren

- **Decision:** Die Messung hält das Licht nicht fest.
- **Reason:** Vom Nutzer so entschieden.
- **Trade-offs:** Quoten verschiedener Messungen sind bei anderem Licht nicht vergleichbar.

### Start per Befehl

- **Decision:** Start per Befehl auf Mac und Windows, `.exe` später.
- **Reason:** Ein Installer verbessert die Erkennung nicht.
- **Trade-offs:** Python muss auf dem Zielrechner eingerichtet sein.

## Risiken

| Risiko | Umgang |
|---|---|
| 3 Kameras laufen nicht stabil gleichzeitig | Zuerst testen, vor jeder weiteren Entwicklung |
| Tageslicht wechselt | Testwürfe bei verschiedenem Licht, später evtl. LED-Ring |
| Kamerazugriff auf Windows ungeprüft | Testen, sobald der Rechner verfügbar ist. Bis dahin nur Tests mit gespeicherten Bildern |
| Darts verdecken sich | Double-Ring möglichst ganz ins Bild bringen, unsichere Treffer als "knapp" markieren |

## Reihenfolge

1. Gleichzeitigen Betrieb der 3 Kameras messen
2. Kalibrierung und Punkteberechnung
3. Einzelnen Dart erkennen, zuerst mit gespeicherten Bildern
4. Ganze Aufnahme und Live-Anzeige
5. 100 Testwürfe auswerten

## Verweise

- [Demo-Seite des Brainstormings](../../../docs/brainstorm/index.html), dort liegen auch die `.drawio`-Quellen
- [OpenCV-Dokumentation](https://docs.opencv.org/4.x/)
- [FastAPI-Dokumentation](https://fastapi.tiangolo.com/)
