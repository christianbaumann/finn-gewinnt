---
datetime: 2027-01-02T11:15:00+01:00
author: Christian Baumann
tags: [vision, detection, performance, live]
---

# Erkennung in eigenem Thread

## Ziel

Während ein Dart berechnet wird, nimmt `Scene` weiter Bilder auf. Jeder Dart bekommt so eigene Bilder, auch auf einem langsamen Rechner.

**Nicht dabei:** zwei Darts im selben Ereignis trennen ([3D-Dart](../2027-01-01-3d-dart-second-opinion/design.md#mehrere-darts-je-ereignis)), kürzere Ruhezeit ([Treffer schneller anzeigen](../2027-01-01-faster-detection/design.md)).

## Ausgangslage

Am 2027-01-01 fehlten 21 Darts in der Wertung, der Nutzer hat sie von Hand ergänzt:

| Darts | Befund an den Bildern |
|---|---|
| 15 | Zwei neue Darts in einem Ereignis, nur einer wurde gemeldet |
| 1 | Steckte schon im Bild der leeren Scheibe ([eigene Änderung](../2027-01-02-stuck-and-edge-darts/design.md)) |
| 5 | Ohne Bild, ungeklärt |

13 der 15 Doppelwürfe sind genau Dart 2 und 3. Dazu passt: `LiveSession.step` liest Bilder und rechnet nacheinander, und der Akku des Laptops war fast leer.

```text
heute:  Dart 1 -> recognize .......................... -> nächstes Bild: Dart 2 + 3
                            Dart 2 trifft  Dart 3 trifft

neu:    Scene:      Dart 1 -> Dart 2 -> Dart 3           je Dart ein Shot
        Erkennung:         [1 ........][2 ........][3 ........]
```

**Nicht belegt:** dass die Rechenzeit die Ursache war. Zeiten wurden nicht gespeichert. Diese Änderung speichert sie.

Gelaufen ist die installierte v0.1.0: Sie ergibt alle 102 gespeicherten Live-Ergebnisse genau, `988214d` (der Repo-Stand auf dem Rechner) nur 70.

## Ablauf

```text
Thread Kameras                         Thread Erkennung
LiveSession.step
  Scene.update                         wartet auf den nächsten Auftrag
    Änderung in Ruhe  -> Shot ------>  recognize(Shot)
    Scheibe leer      -> gezogen --->  der Reihe nach, erst nach allen Shots davor
                                         NewDart      -> Dart zur Aufnahme
                                         ohne Achse   -> Unrecognized
                                         gezogen      -> Aufnahme beenden
```

- Eine Warteschlange, ein Thread. Die Reihenfolge der Würfe bleibt damit erhalten
- `recognize` läuft ohne `LiveSession._lock`, sonst steht die Anzeige
- Ob ein Dart steckt (`Scene._occupied`), steht erst mit dem Ergebnis fest. "Gezogen" gilt daher nur, wenn bis dahin ein Dart erkannt oder von Hand ergänzt wurde, wie heute

| Aktion bei wartenden Aufträgen | Verhalten |
|---|---|
| "Nächste Aufnahme" | wartet, bis alles davor gerechnet ist |
| Neues Spiel, Neukalibrieren | verwirft wartende Aufträge und ein noch laufendes Ergebnis |
| "Rückgängig" | gesperrt, wie bei neuen Darts |
| Treffer von Hand | sofort. Ist die Aufnahme dann voll, zählt ein spätes Ergebnis nicht, wie heute |

Die Anzeige nennt als Phase "rechnet", solange Aufträge warten.

## Gespeicherte Werte

`meta.json`, je Aufnahme und je Dart mit Bildern:

```json
{
  "app": {"version": "0.1.0", "installed": true, "commit": null},
  "darts": [{"timing": {"quiet": 0.31, "frame_gap": 0.04, "waited": 0.0, "computed": 0.17}}]
}
```

| Wert | Sekunden |
|---|---|
| `quiet` | letzte Bewegung bis Auswertung |
| `frame_gap` | größte Lücke zwischen zwei Bildsätzen seit dem vorigen Ereignis |
| `waited` | in der Warteschlange |
| `computed` | `recognize` |

`commit` nur beim Start aus dem Repo: Dort steht ebenfalls Version 0.1.0, die Nummer allein unterscheidet nicht.

## Berührte Stellen

```text
src/finn_gewinnt/
├── vision/scene.py     # meldet Shot und "gezogen", ruft recognize nicht mehr auf
├── web/recognition.py  # neu: Warteschlange und Thread
├── web/session.py      # übernimmt Ergebnisse, Aktionen bei wartenden Aufträgen
├── app_info.py         # neu: Version, installiert, Commit
└── storage.py          # app und timing in meta.json, ältere Aufnahmen bleiben lesbar
```

`live.js` zeigt die Phase schon heute an. `evaluate`, `detect` und `tools/record.py` rufen `recognize` weiter direkt auf.

## Reihenfolge

- Ausliefern nach PR 1 von [Treffer schneller anzeigen](../2027-01-01-faster-detection/design.md#pr-1-rechenzeit-und-abfrage): `Scene.update` braucht sonst selbst zu viel Rechenzeit
- Vor dem Einbau des 3D-Darts, der je Dart länger rechnet
- Mit [Cricket](../2027-01-02-cricket-clock/design.md), [unklarer Dart](../2027-01-02-hold-unclear-dart/design.md) und [Kamera neu verbinden](../2027-01-02-camera-reconnect/design.md) abstimmen, alle ändern `session.py`
- Danach neuer Installer mit höherer Version

## Abnahme

| Prüfung | Grenze |
|---|---|
| Bildfolge mit 3 Darts, `recognize` künstlich auf 3 s verlängert | 3 Ereignisse, richtige Reihenfolge |
| Dieselbe Folge, danach gezogen | Aufnahme endet erst nach dem dritten Ergebnis |
| 347 echte Darts | gleiches Ergebnis wie vorher |
| Windows-Rechner im Akkubetrieb, 30 Würfe im üblichen Tempo | kein Doppelwurf, `timing` ausgewertet |

Zeigt `timing` bei einem Doppelwurf kurze Rechenzeiten, war die Ursache eine andere. Dann anhand von `quiet` und `frame_gap` weitersuchen.

## Key Decisions

### Aufnehmen und Rechnen trennen

- **Decision:** `recognize` läuft in einem eigenen Thread mit Warteschlange
- **Reason:** Behebt die vermutete Ursache, statt zwei Darts nachträglich zu trennen. Jeder Dart bekommt eigene Bilder, die Reihenfolge stimmt
- **Trade-offs:** `LiveSession` wird komplexer, Ergebnisse können später als die nächste Aktion kommen. Verworfen: nur schneller rechnen (hilft bei Drosselung nicht sicher), `QUIET_S` auf Verdacht senken

### Ein Thread statt mehrerer

- **Decision:** Wartende Darts werden nacheinander berechnet
- **Reason:** Reihenfolge ohne Abgleich. Höchstens 3 Darts warten
- **Trade-offs:** Der dritte Dart erscheint später. Verworfen: Darts parallel rechnen

### "Nächste Aufnahme" wartet

- **Decision:** Erst rechnen, dann wechseln
- **Reason:** Sonst fehlt ein geworfener Dart in der Wertung
- **Trade-offs:** Der Knopf reagiert auf langsamen Rechnern verzögert. Verworfen: wartende Darts verwerfen

### Zeiten und Version speichern

- **Decision:** In jeder Aufnahme
- **Reason:** Ursache und Codestand ließen sich diesmal nur mühsam nachträglich bestimmen
- **Trade-offs:** Zwei Felder mehr im Format

## Verweise

- [Auswertung der Würfe vom 2027-01-01](../2027-01-01-3d-dart-second-opinion/design.md#würfe-vom-2027-01-01)
