<img src="custom_components/teleco_sat/brand/icon.png" alt="" width="128">

# Teleco-Sat-Antenne für Home Assistant

*[English version](README.en.md)*

Mit dieser **inoffiziellen** Integration steuerst du die automatische Sat-Antenne **Teleco TeleSat BT** im Wohnmobil über Home Assistant. Du kannst sie ausfahren, einfahren und den Satelliten wählen, und du siehst, was sie gerade macht. Das läuft direkt über Bluetooth, ohne Internet und ohne die Teleco-App. Sie ist ein privates Projekt und stammt nicht von Teleco.

> **Frühe Version:** Bisher ist die Integration nur mit einer einzigen Antenne ausprobiert. [Was schon getestet ist](docs/tests.md)

**Inhalt:** [Sicherheit](#sicherheit) · [Was du brauchst](#was-du-brauchst) · [Installieren](#schritt-1-installieren) · [Einrichten und koppeln](#schritt-2-einrichten-und-koppeln) · [Bedienen](#bedienen) · [Karte fürs Dashboard](#karte-fürs-dashboard) · [Wenn etwas nicht klappt](#wenn-etwas-nicht-klappt) · [Aktualisieren und entfernen](#aktualisieren-und-entfernen)

## Sicherheit

Diese Integration bewegt eine Schüssel mit Motor auf dem Fahrzeugdach.

- **Nur im Stand ausfahren** und nur, wenn rundherum und nach oben genug Platz ist.
- **Nicht automatisch ausfahren lassen.** Es sieht dann vielleicht niemand hin.
- **Vor jeder Abfahrt selbst nachsehen**, ob die Schüssel eingefahren ist. Verlass dich dafür nicht auf Home Assistant.

Die Schüssel bewegt sich nur, wenn du eine Taste drückst oder bei ausgefahrener Schüssel einen anderen Satelliten wählst.

## Was du brauchst

- eine Sat-Antenne **Teleco TeleSat BT**
- **Home Assistant 2026.10** oder neuer
- **Bluetooth** am Rechner, auf dem Home Assistant läuft, zum Beispiel an einem Raspberry Pi. Er muss nah genug an der Steuereinheit der Antenne sein.

Ob Bluetooth läuft, siehst du unter **Einstellungen → Geräte & Dienste**: Dort muss es den Eintrag **Bluetooth** geben. Läuft Home Assistant bei dir in einem eigenen Docker-Container, musst du Bluetooth vorher dafür freigeben, siehe [Anleitung von Home Assistant](https://www.home-assistant.io/integrations/bluetooth/).

## Schritt 1: Installieren

Es gibt zwei Wege. Mit HACS ist es einfacher, und du bekommst neue Versionen angezeigt.

### Weg A: mit HACS (empfohlen)

[HACS](https://hacs.xyz/docs/use/) ist ein kostenloser Zusatz für Home Assistant, mit dem man Erweiterungen aus der Community installiert. Wenn du ihn noch nicht hast, richte ihn zuerst ein.

1. Klick auf diesen Knopf. Er öffnet das Projekt in deinem HACS:

   [![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxik26&repository=ha-teleco-sat&category=integration)

2. Bestätige, dass das Projekt zu HACS hinzugefügt werden soll.
3. Klick unten rechts auf **Herunterladen** und bestätige.
4. Starte Home Assistant neu: **Einstellungen → System**, dann oben rechts auf das Ein/Aus-Symbol und **Home Assistant neu starten**.

<details>
<summary>Der Knopf geht nicht? So fügst du das Projekt von Hand hinzu.</summary>

1. Öffne **HACS** in der Seitenleiste.
2. Klick oben rechts auf die drei Punkte und dann auf **Benutzerdefinierte Repositories** (englisch „Custom repositories“).
3. Trag als Adresse `https://github.com/maxik26/ha-teleco-sat` ein und wähle als Typ **Integration**.
4. Klick auf **Hinzufügen** und schließ das Fenster.
5. Such in HACS nach **Teleco**, öffne den Eintrag und mach oben bei Punkt 3 weiter.

</details>

### Weg B: von Hand

Dafür brauchst du Zugriff auf den Konfigurationsordner von Home Assistant, also den Ordner, in dem die Datei `configuration.yaml` liegt. Am einfachsten geht das mit der App **Samba share** oder **Studio Code Server**.

1. Lade das Projekt herunter: auf dieser Seite oben auf **Code** und dann auf **Download ZIP**.
2. Entpack die Datei. Darin liegt der Ordner `custom_components/teleco_sat`.
3. Leg im Konfigurationsordner den Ordner `custom_components` an, falls es ihn noch nicht gibt.
4. Kopier den Ordner `teleco_sat` dort hinein. Danach muss es so aussehen:

   ```
   configuration.yaml
   custom_components/
     teleco_sat/
       manifest.json
       ...
   ```

5. Starte Home Assistant neu: **Einstellungen → System**, dann oben rechts auf das Ein/Aus-Symbol und **Home Assistant neu starten**.

## Schritt 2: Einrichten und koppeln

Die Antenne spricht nur mit Geräten, die mit ihr gekoppelt sind. Das erledigst du einmal beim Einrichten. Die Schüssel bewegt sich dabei nicht.

1. **Schließ die Teleco-App auf allen Handys.** Sonst verbindet sich vielleicht das Handy statt Home Assistant.
2. Öffne **Einstellungen → Geräte & Dienste**. Oben unter **Entdeckt** steht die Antenne. Klick dort auf **Hinzufügen**.

   Steht sie nicht da, klick unten rechts auf **Integration hinzufügen** und such nach **Teleco**, oder nimm diesen Knopf:

   [![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=teleco_sat)

3. Lies den Hinweis und bestätige ihn. Ab jetzt hast du **3 Minuten** Zeit.
4. **Gib das Koppeln an der Antenne frei.** Dafür gibt es zwei Möglichkeiten:
   - an der Steuereinheit kurz die Taste **BLUETOOTH** drücken
   - oder am Teleco-Fernseher in den Einstellungen der Sat-Antenne **Teleco BT** einschalten
5. Warte kurz. Sobald die Kopplung steht, geht es von selbst weiter, und die Antenne ist eingerichtet.

Hat es nicht geklappt, zeigt der Dialog mögliche Gründe, und du kannst es gleich noch einmal versuchen.

## Bedienen

Unter **Einstellungen → Geräte & Dienste → Teleco Sat-Antenne** findest du das Gerät mit diesen Funktionen:

| Name | Was es macht | Entität |
|---|---|---|
| **Ausfahren** | Fährt die Schüssel aus und sucht den Satelliten. Das dauert etwa eine Minute. | `button.sat_antenna_deploy` |
| **Einfahren** | Fährt die Schüssel ein. | `button.sat_antenna_retract` |
| **Satellit** | Wählt den Satelliten. Ist die Schüssel eingefahren, gilt die Wahl beim nächsten Ausfahren. **Ist sie ausgefahren, bewegt sie sich sofort.** | `select.sat_antenna_satellite` |
| **Status** | Zeigt zum Beispiel „Eingefahren“, „Sucht Satellit“ oder „Satellit gefunden“, aber auch Fehler. | `sensor.sat_antenna_status` |
| **Batteriespannung** | Spannung, die die Steuereinheit misst. | `sensor.sat_antenna_voltage` |

Der Status wird alle 5 Minuten abgefragt, während einer Fahrt laufend. Wenn du die Antenne mit der Fernbedienung bewegst, kann es also bis zu 5 Minuten dauern, bis Home Assistant es merkt.

## Karte fürs Dashboard

So bekommst du alles auf eine Karte, mit einer Sicherheitsfrage vor dem Ausfahren. Das sieht etwa so aus:

<img src="docs/images/dashboard-card.png" alt="Karte mit Status, Batteriespannung, Auswahl des Satelliten und den Knöpfen Ausfahren und Einfahren" width="504">

1. Öffne dein Dashboard und klick oben rechts auf den Stift.
2. Klick auf **Karte hinzufügen** und wähle ganz unten **Manuell**.
3. Lösch den vorhandenen Text, füg das hier ein und speichere:

```yaml
type: vertical-stack
cards:
  - type: heading
    heading: Sat-Antenne
    icon: mdi:satellite-uplink
  - type: horizontal-stack
    cards:
      - type: tile
        entity: sensor.sat_antenna_status
        name: Status
      - type: tile
        entity: sensor.sat_antenna_voltage
        name: Batteriespannung
  - type: horizontal-stack
    cards:
      - type: tile
        entity: select.sat_antenna_satellite
        name: Satellit
        features:
          - type: select-options
      - type: vertical-stack
        cards:
          - type: tile
            entity: button.sat_antenna_deploy
            name: Ausfahren
            hide_state: true
            tap_action: &ausfahren
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.sat_antenna_deploy
              confirmation:
                text: Steht das Wohnmobil und ist über der Schüssel alles frei?
            icon_tap_action: *ausfahren
          - type: tile
            entity: button.sat_antenna_retract
            name: Einfahren
            hide_state: true
            tap_action: &einfahren
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.sat_antenna_retract
            icon_tap_action: *einfahren
```

## Wenn etwas nicht klappt

**Home Assistant findet die Antenne nicht**
- Hat die Steuereinheit Strom, ist also die 12-Volt-Anlage an?
- Gibt es unter **Einstellungen → Geräte & Dienste** den Eintrag **Bluetooth**?
- Steht der Rechner nah genug an der Steuereinheit? Metall und Möbel dazwischen schwächen Bluetooth stark.

**Das Koppeln klappt nicht**
- Ist die Teleco-App auf allen Handys geschlossen?
- Hast du das Koppeln erst freigegeben, nachdem du den Dialog bestätigt hast?
- Sind schon vier Geräte mit der Antenne gekoppelt? Mehr passen laut Anleitung nicht.

**„Die Antenne ist nicht erreichbar“ oder „nicht in Reichweite“**
- Prüf Strom und Abstand wie oben.
- Ist gerade ein Handy mit der Teleco-App verbunden? Schließ die App und warte bis zu 5 Minuten.

**Es klappt immer noch nicht**

[Schreib ein Issue](https://github.com/maxik26/ha-teleco-sat/issues) und beschreib, was passiert. Ein Protokoll hilft sehr: Öffne die Integration, klick auf die drei Punkte, aktiviere die **Debug-Protokollierung**, mach den Fehler noch einmal und schalte sie wieder aus. Dann lädt der Browser eine Datei herunter. Darin steht auch die Bluetooth-Adresse deiner Antenne. Wenn du sie nicht zeigen willst, ersetz sie vorher.

## Aktualisieren und entfernen

**Aktualisieren:** HACS zeigt neue Versionen unter **Einstellungen** an. Nach dem Installieren Home Assistant neu starten. Ohne HACS ersetzt du den Ordner `teleco_sat` durch den neuen und startest neu. Die Kopplung bleibt erhalten.

**Entfernen:** Lösch zuerst die Integration unter **Einstellungen → Geräte & Dienste**. Danach entfernst du sie in HACS oder löschst den Ordner `teleco_sat` und startest Home Assistant neu.

## Mehr

- [Was getestet ist](docs/tests.md)

Das ist ein privates Projekt. Es gehört nicht zu Teleco und wird von Teleco weder unterstützt noch geprüft. Teleco und TeleSat sind Namen ihres jeweiligen Inhabers. Benutzung auf eigene Gefahr.

**Lizenz:** [Apache 2.0](LICENSE). Kurz gesagt: Jeder darf die Integration kostenlos nutzen, weitergeben und verändern. Wer sie weitergibt, auch in veränderter Form, muss die Lizenz und den Verweis auf dieses Projekt aus der Datei [NOTICE](NOTICE) mitliefern und Änderungen kenntlich machen. Es gilt der Text der Lizenz.
