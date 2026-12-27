# Was getestet ist

*[English version](tests.en.md) · [Zurück zur Anleitung](../README.md)*

## Mit einer echten Antenne

| Funktion | Stand |
|---|---|
| Status, Spannung, Satellitenliste | an einer echten Antenne getestet |
| Ausfahren mit Satellitensuche, Einfahren | an einer echten Antenne getestet |
| Koppeln beim Einrichten | nur mit einer Simulation getestet |
| Anderen Satelliten wählen | nur mit einer Simulation getestet |
| Schüssel von Hand bewegen | nicht enthalten |
| Bluetooth-Proxys | nicht getestet |

Getestet mit einer TeleSat BT und Home Assistant 2026.12 auf einem Raspberry Pi 5.

Wenn du es mit deiner Antenne ausprobierst, [schreib bitte ein Issue](https://github.com/maxik26/ha-teleco-sat/issues): welches Modell du hast und was geklappt hat.

## Was die Integration sendet

- Ein Fahrbefehl geht nur raus, wenn du eine Taste drückst oder bei ausgefahrener Schüssel einen Satelliten wählst, und dann genau einmal.
- Alles andere sind reine Abfragen.
- Befehle für die Firmware sendet die Integration nie.

## Automatische Tests

Bei jeder Änderung laufen auf GitHub die Tests und die offizielle Prüfung von Home Assistant (hassfest). Die Tests benutzen eine nachgebaute Antenne, es bewegt sich nichts.

So startest du sie selbst, mit Python 3.14:

```
pip install -r requirements_test.txt
pytest
```
