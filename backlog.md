# Backlog

## Klickmarkierungen schon bei der ersten Kalibrierung

Ist: Die großen Kreise und der Pfeil im Klickbild erscheinen nur, wenn für die Kamera schon eine Kalibrierung in `data/calibration/` gespeichert ist. Beim ersten Mal fehlt die Hilfe, also dann, wenn man sie am meisten braucht.

Soll: Die ungefähren Klickstellen erscheinen auch ohne gespeicherte Kalibrierung.

## Fadenkreuz als Mauszeiger beim Kalibrieren

Soll: Über dem Klickbild ist der Mauszeiger ein Fadenkreuz.

Hinweis: `index.html` setzt bereits `cursor: crosshair`. Zuerst klären, ob es im Browser nicht erscheint oder zu unauffällig ist.

## Plötzlicher Lichtwechsel in der Live-Anzeige

Ist: Eine Lampe an oder aus kann einen Treffer "unklar" erzeugen. Ändert sich dabei auch die Lichtrichtung, wird womöglich das Ziehen der Darts nicht erkannt ("Nächste Aufnahme" drücken). Gleichmäßige, langsame Änderungen sind abgedeckt.

Soll: Ein Lichtwechsel zählt nicht.

## Einziger Dart fällt heraus

Ist: Fällt der erste Dart der Aufnahme wieder heraus, gilt die Scheibe als leergezogen und die nächste Aufnahme beginnt.

Soll: Die Aufnahme läuft weiter.

## Zugeschnittene Bilder ergeben andere Ergebnisse als live

Ist: Auf die Scheibe zugeschnittene Bilder schneiden Flights ab. In 2 von 21 mitgeschnittenen Würfen ergab die Wiedergabe ein anderes Feld als die Live-Auswertung.

Soll: Gespeicherte Würfe ergeben dasselbe Feld wie live. Vor Task 05 klären (Rand vergrößern oder ungeschnitten speichern).
