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

Ist: Fällt der erste Dart der Aufnahme wieder heraus, gilt die Scheibe als leergezogen und die nächste Aufnahme beginnt. Nur im 501-Spiel holt "Rückgängig" sie zurück.

Soll: Die Aufnahme läuft weiter.

## Beendete Aufnahme korrigieren

Ist: Mit dem Ziehen der Darts ist die Aufnahme weg. Korrigieren und Bestätigen gehen nur davor. Nur im 501-Spiel holt "Rückgängig" sie zum Korrigieren zurück, ohne Bestätigen.

Soll: Die vorige Aufnahme bleibt bis zum nächsten Treffer änderbar.

## Hintergrundbewegung genau in Verlängerung eines Darts

Ist: Bewegt sich hinter der Scheibe etwas Längliches exakt in der Achse des Darts, setzt die Kamera das Spitzenende weit neben die Scheibe und kann das Ergebnis verfälschen.

Soll: Die Achse endet am Dart. Eine reine Grenze für den Spitzenabstand taugt nicht: echte Achsen reichen bis 366 mm, falsche lagen bei 540 mm.

## Neustart und verrutschte Kamera an der echten Scheibe prüfen

Ist: Nur mit gespeicherten und simulierten Bildern geprüft.

Soll: Mit leerer Scheibe `uv run finn-gewinnt live` starten und von Hand prüfen:

1. Programm beenden, zwei USB-Kameras an den Anschlüssen tauschen, neu starten: keine neuen Klicks, keine Warnung, Treffer stimmen.
2. 3 Darts werfen und ziehen, Hand kurz vor die Scheibe halten, Licht ändern: keine Warnung.
3. Eine Kamera leicht verdrehen: Warnung für genau diese, der Link führt zur Neukalibrierung.

## Zwei übersehene Darts in einer Aufnahme

Ist: Nur die Bilder der letzten nicht erkannten Änderung bleiben, der erste ergänzte Treffer bekommt sie. `evaluate` rechnet ihn dann mit den Bildern des anderen Darts, der zweite hat keine.

Soll: Jeder ergänzte Treffer bekommt seine eigenen Bilder.

## Langzeitstatistik je Spieler

Ist: Das 501-Spiel zeigt Statistik nur je Spiel und speichert die Spiele.

Soll: Auswertung je Spieler über alle gespeicherten Spiele, z. B. Average, höchstes Finish und Doppelquote im Verlauf.

## Ansagen mit der Stimme "Nicole"

Ist: Die Ansagen spricht die männliche britische KI-Stimme `bm_george` (Kokoro-82M).

Soll: Weibliche, hauchige Variante mit der Kokoro-Stimme `af_nicole` (amerikanisch). Zu prüfen: Verständlichkeit aus Wurfentfernung.

## Kamera liefert nur schwarze Bilder

Ist: Am 2026-12-31 lieferte cam1 in 3 gespeicherten Aufnahmen (12:20 bis 12:24) nur schwarze Bilder, ab 12:43 wieder normale. Die Erkennung lief mit 2 Kameras weiter, dabei entstanden 4 Fehlwürfe. Einen eigenen Hinweis auf schwarze Bilder gibt es nicht, nur "verrutscht" mit Link zur Neukalibrierung.

Soll: Ursache klären. Die Live-Anzeige meldet eine schwarze Kamera als solche.
