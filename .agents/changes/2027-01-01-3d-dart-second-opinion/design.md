---
datetime: 2027-01-02T11:15:00+01:00
author: Christian Baumann
tags: [vision, detection, accuracy, 3d-fit]
---

# 3D-Dart als zweite Messung

## Ziel

Jeder Dart wird zweimal gemessen: mit den heutigen Regeln und mit einem 3D-Dart, der an alle Kamerabilder zugleich angepasst wird. Sind sich die Regeln nicht sicher, entscheidet der 3D-Dart. Widersprechen sich beide, erscheint zusätzlich "bitte prüfen".

**Stand 2027-01-02:** Rolle des 3D-Darts nach den [neuen Würfen](#würfe-vom-2027-01-01) geändert, [mehrere Darts je Ereignis](#mehrere-darts-je-ereignis) ergänzt.

**Nicht dabei:** KI, neue Hardware, mehrere Achsen je Kamera (siehe [Danach](#danach)).

## Ausgangslage

- 345 von 347 echten Würfen richtig, aber an denselben Würfen eingestellt. Beim Werfen waren es 315 (90,8 %), siehe [`genauigkeit.md`](../../../docs/genauigkeit.md)
- Neue Würfe liegen seit dem 2027-01-01 vor, aber nur Aufnahmen mit Fehlern
- Ein Fehler in einer Linie schlägt heute auf den Schnittpunkt durch, weil jede Kamera für sich entscheidet

```text
heute:  cam1 -> Linie \
        cam2 -> Linie  > Schnittpunkt
        cam3 -> Linie /

neu:    3D-Dart (Einstich, Neigung, Drehung) -> deckt er die Änderung in allen Bildern?
```

## Prototyp

Gemessen am 2027-01-01 mit [`prototype/exp.py`](prototype/exp.py). Die Suche ist frei über die ganze Scheibe und kennt die Achsen der Regeln nicht. Grundlage sind Dartmodell und Deckungsmaß aus [`tools/synth/rebuild.py`](../../../tools/synth/rebuild.py).

| 347 echte Würfe | Richtig |
|---|---|
| Regeln beim Werfen | 315 |
| 3D-Dart allein | 324 |
| Regeln heute | 345 |

| Vergleich mit den Regeln von heute | Einig | davon falsch | Uneinig |
|---|---|---|---|
| Bilder unverändert | 324 | 1 | 23 |
| Bilder unter 1 px verschoben, 2 Läufe | 638 | 0 | 56 |

- Bei den 23 Widersprüchen haben 22-mal die Regeln recht, 1-mal der 3D-Dart
- Von den 32 Fehlern beim Werfen liest der 3D-Dart 31 richtig
- `real-*` ohne `real-moved-only-1`: nur 2 von 7 richtig, mit vier anderen Maßsätzen 2 bis 3. 6 der 7 damaligen Fehler hätte er durch Widerspruch gemeldet
- Zeit: im Median 1,9 s je Dart auf dem Mac

**Grenzen der Aussage:**

- 315 der 347 Felder hat der Nutzer nur bestätigt, nicht korrigiert. Das begünstigt die Regeln
- Der Referenzdart ist dem meist geworfenen Dart nachgebaut, die Brennweite an dessen echten Würfen geschätzt. Für diesen Dart ist das Ergebnis also eher zu gut

## Würfe vom 2027-01-01

45 Aufnahmen vom Windows-Rechner (`0ea8be3`, `f21e965`), geworfen mit v0.1.0. Soll je Ereignis am Bild geprüft, gemessen mit [`prototype/two_darts.py`](prototype/two_darts.py) und dem schnelleren `fit_dart` aus Task 01.

| Richtige Darts | Regeln heute | 3D-Dart allein | Regeln + 3D-Dart |
|---|---|---|---|
| 84 einzelne | 67 | 77 | **78** |
| 30 in 15 Doppelwürfen | 8 | | **23**, mit Suche nach dem zweiten |
| 347 alte | 345 | 339 | 345 |

| Widerspruch, neue und alte einzelne Darts | 3D-Dart richtig | Regeln richtig | keiner |
|---|---|---|---|
| Regeln "knapp" | 10 | 3 | 1 |
| Regeln "sicher" | 0 | 2 | 0 |

**Grenzen der Aussage:**

- Gespeichert wurden nur Aufnahmen mit mindestens einem Fehler. Daraus folgt keine Trefferquote, und die Regeln schneiden zu schlecht ab
- Die Auswahl nach "knapp" und "sicher" ist an genau diesen Würfen abgelesen
- Die Deckung des 3D-Darts trennt nicht: Er irrt auch bei 0,64 und 0,67
- Meist arbeiteten nur 2 Kameras. Diese Würfe bleiben, zählen aber getrennt von denen mit 3 Kameras

## Ablauf

```text
scene.recognize
├── nur ein steckender Dart bewegt?   wie heute, dann kein Treffer
├── find_dart_axis je Kamera, locate  wie heute        -> Treffer R
├── 3D-Dart anpassen                  neu              -> Treffer M oder Enthaltung
├── Vergleich
│     M enthält sich            -> R, wie heute
│     R = M                     -> R, Status wie heute
│     R ≠ M, R "sicher"         -> R, "knapp", Hinweis "bitte prüfen"
│     R ≠ M, R "knapp"          -> M, "knapp", Hinweis "bitte prüfen"
│     nur M                     -> M, "knapp", Hinweis "bitte prüfen"
└── genug Änderung übrig?       -> nächster Dart, "knapp", Hinweis "bitte prüfen"
```

Verglichen wird das Feld, nicht der Punkt.

### Mehrere Darts je Ereignis

Reserve für den Fall, dass trotz [eigenem Thread](../2027-01-02-recognition-thread/design.md) zwei Darts in einem Ereignis landen.

```text
ersten Dart samt Rand aus der Änderung ausblenden
└── Rest in mindestens 2 Kameras ab 250 px?  -> 3D-Dart erneut anpassen
      Deckung ab etwa 0,43                   -> weiterer Dart
      sonst                                  -> fertig
```

- Höchstens so viele Darts, wie in der Aufnahme noch fehlen
- Reihenfolge unbekannt, sortiert nach Deckung. Die Summe stimmt, beim Auschecken muss der Nutzer prüfen
- Prototyp: zweiter Dart in 13 von 15 Doppelwürfen gefunden, 10 ganz richtig. Erfunden bei 3 von 347 alten und 0 von 84 neuen einzelnen Darts. Die Schwelle ist an den neuen Würfen abgelesen
- Eng beieinander steckende Darts trennt er nicht zuverlässig (`180129-026`, `182146-023`)

### Dartmaße

```text
unbekannter Dart      -> allgemeines Modell: Achse und Schaft zählen viel, Flights wenig
bestätigte Würfe      -> Maße passen sich an
Modell passt schlecht -> Enthaltung, es gelten nur die Regeln
```

### Schnittstellen

```python
# vision/dart_fit.py (neu)
class DartShape: ...            # Längen und Durchmesser in mm, GENERIC_SHAPE für unbekannte Darts
def fit_dart(before, after, empty, calibrations, axes, shape) -> BoardPoint | None   # None: Enthaltung

# vision/dart_shape.py (neu)
def estimate_shape(throws, calibrations, start) -> DartShape     # aus bestätigten Würfen

Hit.check, Dart.check: bool = False      # "bitte prüfen", entfällt nach einer Korrektur
Recognition.hits: tuple[Hit, ...]        # statt hit, NewDart ebenso
Shot.shape                               # steht in meta.json, damit evaluate wie live rechnet
```

Kameramodell und Lage des Darts ziehen aus `tools/synth/` nach `src/finn_gewinnt/vision/`, `tools/synth` nutzt sie von dort.

## Reihenfolge

```text
0. Voraussetzung: Erkennung in eigenem Thread, sonst entstehen mehr Doppelwürfe
1. Versuch:   Tempo und unbekannte Darts           -> Abbruch möglich
2. Testdaten: Solls berichtigen, Testfälle wählen
3. Einbau:    zweite Messung, Vergleich, Hinweis
4. Mehrere Darts je Ereignis
5. Maße:      Anpassung aus bestätigten Würfen
6. Abnahme:   100 neue Würfe
```

Schritt 0 muss vor Schritt 3 auf `main` sein. Die Suche nach weiteren Darts entsteht schon vor der Windows-Messung, damit diese sie mitmisst. Reißt der 3D-Dart die Zeitgrenze, entfällt sie.

Schritt 1 klärt beide Hauptrisiken, bevor etwas eingebaut wird:

- **Tempo:** am Windows-Rechner messen. Ansatz: Suche an den vorhandenen Achsen beginnen. Damit ist die zweite Messung nicht mehr ganz unabhängig, die Zahlen oben sind dann neu zu messen
- **Unbekannte Darts:** allgemeines Modell an den `real-*`-Würfen und an künstlichen Würfen mit anderen Darts prüfen

### Abbruchgrenzen nach Schritt 1

| Prüfung, mit dem allgemeinen Modell | Grenze |
|---|---|
| Langsamster Dart samt Ruhe, Windows-Rechner | unter 1 s, notfalls nur bei "knapp" |
| 347 echte Würfe: einig, aber falsch | höchstens 1 |
| 347 echte Würfe: uneinig | höchstens 35 |
| 7 `real-*`-Fehler von damals: nicht dasselbe falsche Feld | mindestens 6 |
| Künstliche Würfe mit anderen Darts: einig, aber falsch | höchstens 1 % |

Reißt eine Grenze, endet die Änderung ohne Einbau. Die Messung kommt dann nach [`genauigkeit.md`](../../../docs/genauigkeit.md).

## Testdaten

- **Soll je Ereignis:** Mehrere Korrekturen stehen am falschen Bild, etwa alle drei in `182632-032`. `meta.json` bekommt je Ereignis `expected`, eine Liste von Feldern, auch leer. `evaluate` nutzt sie, sonst wie bisher `confirmed`. Startliste in [`prototype/two_darts.py`](prototype/two_darts.py), die strittigen `180129-026`, `180304-029` und `182944-037` hat der Nutzer festgelegt. Damit sind es 32 Darts in 16 Doppelwürfen
- **Testfälle:** etwa 8 typische nach `tests/fixtures/real-*`, darunter 3 Doppelwürfe. Der Rest dient nur der Messung
- **Übrige Bilder aus `main` entfernen**, sie liegen im öffentlichen Repo. Die `meta.json` mit den Solls bleiben. Vorher am Windows-Rechner und am Mac außerhalb des Repos sichern: Der nächste `git pull` löscht sie dort sonst. Die Historie bleibt

## Abnahme

| Prüfung | Grenze |
|---|---|
| 100 neue Würfe, 3 Kameras, verschiedene Darts, nicht zum Einstellen genutzt, **alle** bestätigt und gespeichert | mindestens 95 % richtig |
| Erfundene Darts darin | höchstens 1 |
| Dazu schnelle Doppelwürfe, getrennt gezählt | nur gemessen |
| Fehler ohne Hinweis darin | höchstens 1 |
| Unnötige Hinweise | keine, nur [gemessen](#offen) |
| `turns`, `turns-check`, `turns-check2` | mindestens 190/191, 69/70, 86/86 |
| `real-*`, `dart-*`, `synth-*` | weiter grün |
| Ergebnis je Dart samt 0,3 s Ruhe, Windows-Rechner | unter 1 s |

Der alte Stand wird an denselben 100 Würfen nachgerechnet, so bleibt der Vergleich möglich.

## Key Decisions

### Zweite Messung statt weiterer Regeln

- **Decision:** 3D-Dart über alle Kameras, zusätzlich zu den Regeln
- **Reason:** Er macht andere Fehler als die Regeln, Übereinstimmung ist fast immer richtig. Die Regeln haben an den alten Würfen kaum noch Spielraum
- **Trade-offs:** Mehr Rechenzeit, ein Dartmodell ist nötig. Verworfen: LED-Ring zuerst (hilft nicht gegen Verdeckung), eigenes KI-Modell (hebt "ohne KI" auf, Training und Pflege), nur neu messen (verbessert nichts), die Regeln ersetzen (324 statt 345)

### 3D-Dart gewinnt, wenn die Regeln "knapp" sind

- **Decision:** Bei "sicher" gilt das Feld der Regeln, bei "knapp" das des 3D-Darts. Der Hinweis erscheint in beiden Fällen
- **Reason:** Bei "knapp" hatte der 3D-Dart 10-mal recht, die Regeln 3-mal. An den alten Würfen kostet es nichts
- **Trade-offs:** An denselben Würfen abgelesen, die Abnahme muss es bestätigen. Verworfen: Regeln gewinnen immer (so das Design bis 2027-01-01, Fehler würden nur gemeldet), gute Deckung entscheidet (trennt nicht), nur die Regeln nachbessern (wieder Einzelfälle)

### Zweiten Dart nur als Reserve suchen

- **Decision:** Erst der eigene Thread, dann die Suche nach weiteren Darts
- **Reason:** Eigene Bilder je Dart sind zuverlässiger als das Trennen: 23 von 30 Darts richtig
- **Trade-offs:** Zusätzliche Rechenzeit, noch nicht gemessen, aber nur bei genug restlicher Änderung. Verworfen: weglassen, schnelle Würfe bleiben möglich

### Würfe mit 2 Kameras behalten

- **Decision:** Zum Messen nutzen, getrennt auswerten
- **Reason:** Sie enthalten fast alle Doppelwürfe, und eine Kamera kann wieder ausfallen
- **Trade-offs:** Sie sagen wenig über den Normalfall mit 3 Kameras

### Dartmaße aus bestätigten Würfen

- **Decision:** Maße passen sich an, unbekannte Darts funktionieren ab dem ersten Wurf mit einem allgemeinen Modell
- **Reason:** Keine Eingabe nötig, auch Gäste können spielen
- **Trade-offs:** Das allgemeine Modell ist ungetestet, andere Maße allein halfen kaum. Verworfen: Maße je Spieler eingeben, feste Darttypen zur Auswahl

### Gelernte Maße je Spieler speichern

- **Decision:** `data/darts.json`, je Spieler ein Satz, ohne Spiel ein gemeinsamer. Gelernt wird nur bei "Aufnahme bestätigen"
- **Reason:** Nur bestätigte Würfe sind verlässlich, Spieler werfen meist denselben Dart
- **Trade-offs:** Wer nie bestätigt, bleibt beim allgemeinen Modell. Wechselt ein Spieler den Dart, passen die Maße erst nach neuen bestätigten Würfen

### Bei jedem Dart rechnen

- **Decision:** Die zweite Messung läuft immer, nicht nur bei "knapp"
- **Reason:** Sonst bleiben falsche "sicher" unentdeckt
- **Trade-offs:** Jeder Dart kostet Rechenzeit. Verworfen: nur Dart 2 und 3

### Tempo zuerst, mit Abbruch

- **Decision:** Reicht das Tempo nicht, rechnet die zweite Messung nur bei "knapp" (etwa ein Drittel der Würfe). Reicht auch das nicht, wird abgebrochen
- **Reason:** 1,9 s liegen weit über dem Ziel, der Rest lohnt nur mit einer Lösung dafür
- **Trade-offs:** Der Versuch kann ohne Code enden. Verworfen: 1,5 s Wartezeit, Hinweis nachreichen (die Ansage ist dann gesprochen)

### Neue Würfe nach dem Bau

- **Decision:** 100 neue Würfe erst zur Abnahme
- **Reason:** Vom Nutzer so entschieden. Aus den gespeicherten Bildern lässt sich auch der alte Stand auswerten
- **Trade-offs:** Bis dahin wird nur an bekannten und künstlichen Würfen entwickelt. Verworfen: Aufnahme vor dem Bau, Abnahme ohne neue Würfe

## Offen

**Wie viele Hinweise sind überhaupt nötig?** Vom Nutzer entschieden: keine Grenze vorab, sondern testen. Die 100 neuen Würfe zeigen, wie oft der Hinweis kommt und wie viele Fehler er meldet, danach legt der Nutzer die Empfindlichkeit fest. An denselben Würfen eingestellt, ist sie dann nicht unabhängig belegt. Hinweise erscheinen nur sichtbar, ohne Ansage.

## Danach

Nächster Schritt: mehrere Achsen je Kamera, die stimmige Kombination zählt, nach dem Vorbild von [Tikka-Vision](https://github.com/teemusaila/Tikka-Vision) (MIT, 3 Kameras).

| Weitere Idee | Quelle | Stand |
|---|---|---|
| Kamera ohne Achse am Schnittpunkt der anderen absuchen | [ocd](https://github.com/OpenCoreDarts/ocd), `open-dart-detection/model/geometry_tip.py` | später |
| LED-Ring | [Studie Ljubljana 2023](https://erk.fe.uni-lj.si/2023/papers/zgonc(primerjava_metod).pdf): bei Raumlicht über 15 % der Darts übersehen, mit LED keiner | getrennt entscheiden |
| Mehrere Bilder je Wurf mitteln | Tikka-Vision, ocd | erst prüfbar, wenn Bildserien gespeichert werden |
| Kleines KI-Modell | ocd: 99,4 statt 95,8 %, eigene Angabe | gegen "ohne KI", Lizenz der Gewichte im Installer unklar |
| 4. Kamera | Trend bei Kaufsystemen | keine Messung gefunden |
| Belichtung fest einstellen | [DartPilot](https://github.com/xXCrusaderXx/DartPilot/blob/main/docs/hardware.md): mit OV9732 fast schwarzes Bild | verworfen |
| Höhere Auflösung | [Autodarts](https://docs.autodarts.io/getting-started/cameras/): laut Anbieter ohne Wirkung | verworfen |

## Verweise

- [Erkennung in eigenem Thread](../2027-01-02-recognition-thread/design.md)
- [Steckende Darts und Randdarts](../2027-01-02-stuck-and-edge-darts/design.md)
- [Design der Darterkennung](../2026-12-29-dart-detection/design.md)
- [Achse am Barrel und sichtbare Stahlspitze](../2026-12-31-axis-and-steel-tip/design.md)
- [Falsch gelesene Würfe korrigieren](../2026-12-31-fix-misread-throws/design.md)
