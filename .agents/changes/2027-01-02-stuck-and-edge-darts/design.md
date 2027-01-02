---
datetime: 2027-01-02T11:15:00+01:00
author: Christian Baumann
tags: [vision, scene, detection]
---

# Steckende Darts und Randdarts richtig verfolgen

## Ziel

Ziehen zählt nie als Wurf, und ein Dart am Rand beendet die Aufnahme nicht.

**Nicht dabei:** Einstich von Randdarts genauer bestimmen.

## Ausgangslage

Zwei Aufnahmen vom 2027-01-01 begannen mit Darts im Bild der "leeren" Scheibe:

| Aufnahme | Folge |
|---|---|
| `20270101-182632-032` | 3 Darts außerhalb der Wertung, ihr Ziehen zählte als Wurf "0" |
| `20270101-162815-044` | Dart im Bull steckte schon und wurde nicht erkannt |

Nachgestellt mit `Scene` auf `main`:

| Fall | Ergebnis heute | Prototyp |
|---|---|---|
| App startet mit steckenden Darts, dann Ziehen | `NewDart` statt nichts | [`pull.py`](prototype/pull.py) |
| Leere Scheibe bekannt, normale Darts ziehen | richtig | [`pull.py`](prototype/pull.py) |
| 3 Randdarts nacheinander | `DartsPulled` schon beim nächsten Dart, das Ziehen danach oft `NewDart` | [`edge.py`](prototype/edge.py) |

**Grenze:** Die Randdarts sind aus einem einzigen Bild zusammengesetzt, in 6 Reihenfolgen. Falsch gemeldet wurde in allen 6. Echte Folgen fehlen.

### Ursachen

Von den drei Randdarts liegen zusammen nur 568 (`cam2`) und 806 (`cam3`) veränderte Pixel in der Scheibe.

```text
MAX_EMPTY_CHANGE_PX = 1000   alle drei zusammen gelten noch als leere Scheibe
                             -> nächster Dart: "wieder leer" -> DartsPulled

MIN_CHANGE_PX = 250          ein einzelner Randdart kann darunter liegen
                             -> Scene._follow nimmt ihn ins Leerbild auf
                             -> sein Ziehen sieht aus wie ein neuer Dart
```

Beim Start mit Darts fehlt ein Bild der leeren Scheibe ganz. Welcher der Wege zu `182632` führte, ist nicht gespeichert.

## Lösung

```text
Änderung in Ruhe
├── gleicht der leeren Scheibe UND die Änderung geht zu ihr zurück   -> gezogen
├── geht überwiegend zu ihr zurück                                  -> Dart entfernt, kein Treffer
└── sonst                                                           -> neuer Dart
```

| Stelle in `vision/scene.py` | Änderung |
|---|---|
| `_is_empty_again` | Ähnlichkeit reicht nicht mehr, der Anteil zurück zur leeren Scheibe muss wie in `_is_removal` über `REMOVAL_SHARE` liegen |
| `_follow` | Das Leerbild folgt nur dem Licht: Auch gegenüber dem ersten Leerbild der Aufnahme bleibt die Änderung unter `MIN_CHANGE_PX` |
| `Scene.__init__` | Die Kalibrierbilder (`references`) zeigen die leere Scheibe und dienen als weiterer Vergleich, solange keine leere Scheibe gesehen wurde |

**Offen:** Ob die Kalibrierbilder dafür taugen. Licht und Einstichlöcher ändern sich seit der Kalibrierung, und die passende Kalibrierung liegt nur am Windows-Rechner. Zuerst dort prüfen. Taugen sie nicht, meldet die App beim Start mit steckenden Darts "Bitte Darts ziehen" und wertet erst ab der leeren Scheibe.

## Abnahme

| Prüfung | Grenze |
|---|---|
| Start mit steckenden Darts, dann Ziehen | kein Treffer |
| `edge.py` als Test, alle 6 Reihenfolgen | kein `DartsPulled` vor dem Ziehen, kein `NewDart` durch das Ziehen |
| Langsam wechselndes Licht ohne Darts | kein Ereignis, wie heute |
| `tests/test_scene.py`, `tests/test_session.py` | weiter grün |
| Am Gerät: je 3 Darts neben die Wertung werfen und ziehen, 5-mal | keine falsche Aufnahme |

## Reihenfolge

Unabhängig vom 3D-Dart. Ändert `scene.py` wie die [Erkennung in eigenem Thread](../2027-01-02-recognition-thread/design.md), aber andere Methoden. Parallel möglich, die Randdarts sind klein und kommen zuerst nach `main`.

## Key Decisions

### Richtung der Änderung statt nur Ähnlichkeit

- **Decision:** "Gezogen" verlangt, dass sich das Bild zur leeren Scheibe zurückbewegt
- **Reason:** Ein Randdart ändert weniger Pixel als Licht und Löcher, eine Schwelle allein trennt das nicht
- **Trade-offs:** Eine Bedingung mehr. Verworfen: `MAX_EMPTY_CHANGE_PX` senken, dann hält ein neues Loch oder Licht die Aufnahme offen

### Erstes Leerbild als Anker

- **Decision:** Das nachgeführte Leerbild darf sich nicht beliebig vom ersten entfernen
- **Reason:** Sonst wandern Randdarts einzeln hinein
- **Trade-offs:** Ein Randdart unter der Schwelle bleibt unerkannt, wird aber nicht mehr Teil der leeren Scheibe. Starker Lichtwechsel läuft weiter über `_adopt`

### Eigene Änderung

- **Decision:** Getrennt vom 3D-Dart
- **Reason:** Der Fehler liegt in `Scene`, ein kleiner Fix kann sofort ausgeliefert werden
- **Trade-offs:** Zwei Änderungen fassen `scene.py` an
