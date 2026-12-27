<img src="custom_components/teleco_sat/brand/icon.png" alt="" width="128">

# Teleco satellite antenna for Home Assistant

*[Deutsche Version](README.md)*

This **unofficial** integration lets you control the automatic motorhome satellite antenna **Teleco TeleSat BT** from Home Assistant. You can deploy it, retract it and choose the satellite, and you can see what it is doing. It works directly over Bluetooth, without internet and without the Teleco app. It is a private project and not made by Teleco.

> **Early version:** So far the integration has been tried with one antenna only. [What has been tested](docs/tests.en.md)

**Contents:** [Safety](#safety) · [What you need](#what-you-need) · [Install](#step-1-install) · [Set up and pair](#step-2-set-up-and-pair) · [Use](#use) · [Dashboard card](#dashboard-card) · [Troubleshooting](#troubleshooting) · [Update and remove](#update-and-remove)

## Safety

This integration moves a motorised dish on the roof of your vehicle.

- **Only deploy the dish while parked** and when there is enough space around and above it.
- **Do not deploy it from an automation.** Nobody may be there to look.
- **Check for yourself before every departure** that the dish is retracted. Do not rely on Home Assistant for this.

The dish only moves when you press a button, or when you choose another satellite while the dish is up.

## What you need

- a **Teleco TeleSat BT** satellite antenna
- **Home Assistant 2026.10** or newer
- **Bluetooth** on the machine that runs Home Assistant, for example a Raspberry Pi. It has to be close enough to the control unit of the antenna.

To see whether Bluetooth works, open **Settings → Devices & services**: there has to be an entry called **Bluetooth**. If you run Home Assistant in your own Docker container, you have to give it access to Bluetooth first, see the [Home Assistant instructions](https://www.home-assistant.io/integrations/bluetooth/).

## Step 1: Install

There are two ways. HACS is easier, and it tells you about new versions.

### Option A: with HACS (recommended)

[HACS](https://hacs.xyz/docs/use/) is a free add-on for Home Assistant that installs extensions from the community. If you do not have it yet, set it up first.

1. Click this button. It opens the project in your HACS:

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxik26&repository=ha-teleco-sat&category=integration)

2. Confirm that the project should be added to HACS.
3. Click **Download** at the bottom right and confirm.
4. Restart Home Assistant: **Settings → System**, then the power symbol at the top right and **Restart Home Assistant**.

<details>
<summary>The button does not work? Add the project by hand.</summary>

1. Open **HACS** in the sidebar.
2. Click the three dots at the top right, then **Custom repositories**.
3. Enter `https://github.com/maxik26/ha-teleco-sat` as the repository and choose **Integration** as the type.
4. Click **Add** and close the window.
5. Search for **Teleco** in HACS, open the entry and continue with step 3 above.

</details>

### Option B: by hand

You need access to the configuration folder of Home Assistant, which is the folder that contains `configuration.yaml`. The easiest way is the app **Samba share** or **Studio Code Server**.

1. Download the project: at the top of this page, click **Code** and then **Download ZIP**.
2. Unpack the file. It contains the folder `custom_components/teleco_sat`.
3. In the configuration folder, create the folder `custom_components` if it does not exist yet.
4. Copy the folder `teleco_sat` into it. The result has to look like this:

   ```
   configuration.yaml
   custom_components/
     teleco_sat/
       manifest.json
       ...
   ```

5. Restart Home Assistant: **Settings → System**, then the power symbol at the top right and **Restart Home Assistant**.

## Step 2: Set up and pair

The antenna only talks to devices that are paired with it. You do this once during setup. The dish does not move.

1. **Close the Teleco app on all phones.** Otherwise the phone may connect instead of Home Assistant.
2. Open **Settings → Devices & services**. The antenna is at the top under **Discovered**. Click **Add**.

   If it is not there, click **Add integration** at the bottom right and search for **Teleco**, or use this button:

   [![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=teleco_sat)

3. Read the note and confirm it. From now on you have **3 minutes**.
4. **Allow pairing on the antenna.** There are two ways:
   - press the **BLUETOOTH** button on the control unit briefly
   - or switch on **Teleco BT** in the satellite antenna settings of the Teleco TV
5. Wait a moment. As soon as the pairing is done, setup continues by itself and the antenna is ready.

If it did not work, the dialog shows possible reasons, and you can try again right away.

## Use

Under **Settings → Devices & services → Teleco Sat-Antenne** you find the device with these functions:

| Name | What it does | Entity |
|---|---|---|
| **Deploy** | Deploys the dish and searches for the satellite. This takes about a minute. | `button.sat_antenna_deploy` |
| **Retract** | Retracts the dish. | `button.sat_antenna_retract` |
| **Satellite** | Chooses the satellite. If the dish is down, the choice is used the next time you deploy it. **If it is up, it moves right away.** | `select.sat_antenna_satellite` |
| **Status** | Shows for example "Retracted", "Searching" or "Satellite found", and also errors. | `sensor.sat_antenna_status` |
| **Battery voltage** | Voltage measured by the control unit. | `sensor.sat_antenna_voltage` |

The status is read every 5 minutes, and continuously while the dish moves. If you move the antenna with the remote control, it can take up to 5 minutes until Home Assistant notices.

## Dashboard card

This puts everything on one card, with a safety question before the dish is deployed. It looks roughly like this (shown in German):

<img src="docs/images/dashboard-card.png" alt="Card with status, battery voltage, choice of satellite and the buttons for deploying and retracting" width="504">

1. Open your dashboard and click the pencil at the top right.
2. Click **Add card** and choose **Manual** at the very bottom.
3. Delete the existing text, paste this and save:

```yaml
type: vertical-stack
cards:
  - type: heading
    heading: Satellite antenna
    icon: mdi:satellite-uplink
  - type: horizontal-stack
    cards:
      - type: tile
        entity: sensor.sat_antenna_status
        name: Status
      - type: tile
        entity: sensor.sat_antenna_voltage
        name: Battery voltage
  - type: horizontal-stack
    cards:
      - type: tile
        entity: select.sat_antenna_satellite
        name: Satellite
        features:
          - type: select-options
      - type: vertical-stack
        cards:
          - type: tile
            entity: button.sat_antenna_deploy
            name: Deploy
            hide_state: true
            tap_action: &deploy
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.sat_antenna_deploy
              confirmation:
                text: Is the vehicle parked and is there enough space above the dish?
            icon_tap_action: *deploy
          - type: tile
            entity: button.sat_antenna_retract
            name: Retract
            hide_state: true
            tap_action: &retract
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.sat_antenna_retract
            icon_tap_action: *retract
```

## Troubleshooting

**Home Assistant does not find the antenna**
- Does the control unit have power, so is the 12 V system on?
- Is there an entry called **Bluetooth** under **Settings → Devices & services**?
- Is the machine close enough to the control unit? Metal and furniture in between weaken Bluetooth a lot.

**Pairing does not work**
- Is the Teleco app closed on all phones?
- Did you allow pairing only after you had confirmed the dialog?
- Are four devices already paired with the antenna? According to the manual, that is the maximum.

**"The antenna cannot be reached" or "is out of range"**
- Check power and distance as above.
- Is a phone connected with the Teleco app right now? Close the app and wait up to 5 minutes.

**It still does not work**

[Open an issue](https://github.com/maxik26/ha-teleco-sat/issues) and describe what happens. A log helps a lot: open the integration, click the three dots, enable **debug logging**, repeat the problem and switch it off again. The browser then downloads a file. It also contains the Bluetooth address of your antenna. If you do not want to show it, replace it first.

## Update and remove

**Update:** HACS shows new versions under **Settings**. Restart Home Assistant after installing them. Without HACS, replace the folder `teleco_sat` with the new one and restart. The pairing is kept.

**Remove:** First delete the integration under **Settings → Devices & services**. Then remove it in HACS, or delete the folder `teleco_sat`, and restart Home Assistant.

## More

- [What has been tested](docs/tests.en.md)

This is a private project. It is not affiliated with, endorsed by or supported by Teleco. Teleco and TeleSat are names of their respective owner. Use it at your own risk.

**License:** [Apache 2.0](LICENSE). In short: anyone may use, share and modify the integration free of charge. Anyone who passes it on, modified or not, has to include the license and the reference to this project from the [NOTICE](NOTICE) file, and has to mark changes. The text of the license applies.
