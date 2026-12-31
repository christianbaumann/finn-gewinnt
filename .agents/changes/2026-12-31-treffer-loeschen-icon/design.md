---
datetime: 2026-12-31T12:00:00+01:00
author: Christian Baumann
tags: [web, live, ui]
---

# Mülleimer je Treffer in der Dart-Tabelle

## Ausgangslage

Löschen braucht heute zwei Klicks: Zeile (oder Punkt auf der Scheibe) wählen, dann "Treffer löschen". Künftig löscht ein Icon in der Zeile direkt.

```
 Dart │ Feld │ Punkte │ Kameras │ Sicherheit │
──────┼──────┼────────┼─────────┼────────────┼─────
 #1   │ T20  │   60   │    -    │  von Hand  │ [🗑]
 #2   │ T20  │   60   │    -    │  von Hand  │ [🗑]
 #3   │      │        │         │            │       leere Zeile: kein Icon
```

(`🗑` steht nur in dieser Skizze für das SVG-Icon.)

## Umfang

| Datei | Änderung |
|---|---|
| [`live.js`](../../../src/finn_gewinnt/web/static/live.js) | `showDarts`: Zelle mit Löschknopf; `#remove` entfällt; `hint` anpassen |
| [`live.html`](../../../src/finn_gewinnt/web/static/live.html) | leere Kopfzelle, Stil für das Icon, Button `#remove` entfällt |
| [`test_browser.py`](../../../tests/test_browser.py) | `test_live_page_shows_darts_and_lost_connection` nutzt `#remove` |
| [`bedienung.md`](../../../docs/bedienung.md#korrigieren) | zwei Stellen nennen "Treffer löschen" |

Backend unverändert: `DELETE /api/darts/{index}?turn=` in [`live_app.py`](../../../src/finn_gewinnt/web/live_app.py) reicht.

## Verhalten

```
Klick auf Icon  ──> DELETE /api/darts/{i}?turn=n ──> Tabelle neu, keine Auswahl
Klick auf Zeile ──> Auswahl zum Korrigieren (wie bisher)
```

- Klick aufs Icon wählt die Zeile nicht (`stopPropagation`)
- Ein Doppelklick löscht nur einen Dart: Klicks mit `event.detail > 1` zählen nicht, wie bei `#next`. Sonst rückt der nächste Dart unter den Mauszeiger und ist auch weg
- Hinweistext nennt das Icon zum Löschen
- Test: nur erfasste Darts haben ein Icon; Doppelklick bei drei Darts lässt zwei übrig

## Key Decisions

### Button "Treffer löschen"

- **Decision:** entfernen
- **Reason:** nur ein Weg zum Löschen
- **Trade-offs:** Wer den Treffer auf der Scheibe wählt, löscht über das Icon der markierten Zeile. Verworfen: Button behalten

### Platz des Icons

- **Decision:** eigene schmale Spalte rechts, ohne Überschrift
- **Reason:** trennt Anzeige und Aktion
- **Trade-offs:** Tabelle wird breiter. Verworfen: in der eingefärbten Zelle "Sicherheit"

### Symbol

- **Decision:** Mülleimer als Inline-SVG, Tooltip und `aria-label` "Treffer #n löschen"
- **Reason:** sieht unter Mac und Windows gleich aus, keine zusätzliche Datei
- **Trade-offs:** etwas mehr Markup als "✕"; das wirkt aber wie "schließen"

### Rückfrage

- **Decision:** keine
- **Reason:** wie beim bisherigen Button; sonst braucht jede Korrektur einen Klick mehr
- **Trade-offs:** Ein versehentlich gelöschter Dart wird per Klick auf die Scheibe ergänzt, dann ohne Kamerabild und als "von Hand"
