# Install Seplos V3 USB (RS485)

You need a USB-to-RS485 adapter and a stack that already exchanges Seplos V3 messages between packs. The reader listens passively. A silent single pack will give no readings.

## 1. Open the app

Use **Home Assistant OS** with a running MQTT broker and the [MQTT integration](https://www.home-assistant.io/integrations/mqtt/).
If you need a broker, install **Mosquitto broker** from **Settings → Apps → Install app**, start it and confirm MQTT under **Settings → Devices & services**.

[![Open Seplos V3 USB (RS485) in Home Assistant](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=b7fb3282_seplos_v3_passive_mqtt&repository_url=https%3A%2F%2Fgithub.com%2Fmneveroff%2Fhome-assistant-apps)

Use the button to open **Seplos V3 USB (RS485)**.
If Home Assistant asks to add the repository, select **Add**.
If the button does not work, follow the [manual steps](#manual-installation).

## 2. Install the app

Select **Install**. The screenshots show local test builds, so the names and version numbers may differ.

![Install Seplos V3 USB (RS485)](usb-1.png)

Wait for installation to finish. **Stopped** is expected at this point. Leave **Start on boot** off until you have checked the readings.

![Installed app ready for configuration](usb-2.png)

## 3. Configure Seplos V3 USB (RS485)

Leave **External MQTT broker** blank when using the Mosquitto app. For an external broker, enter its host, port and credentials.

1. Open **Configuration → Battery USB adapter** and note the devices already listed.
2. Connect the battery link cable to the Home Assistant host. Reopen the selector and choose the new adapter, preferably its stable `/dev/serial/by-id/` path. Leave Zigbee and other radios alone. A CH340 label alone cannot identify the battery cable.
   On narrow screens, long adapter names can run past the edge of the card. Rotate your phone or use a wider screen to compare the full paths before saving.
3. Leave **Number of battery packs** on **auto** for discovery, or choose the known count to flag missing packs at startup. Keep the 10-second update interval and 60-second timeout. Select **Save**.

![Configuration example for Seplos V3 USB (RS485)](usb-3.png)

## 4. Start and verify live readings

Select **Start** and open **Log**.

![Running app and controls](usb-4.png)

Check **Log** for the selected port and detected pack addresses. Open **Settings → Devices & services → MQTT** and look for **Battery** and one **Battery pack N** device per physical pack.
Check the reporting count against the stack and compare a pack’s charge with the battery display.
[Compare the stack and pack device pages](../../README.md#stack-and-pack-readings).

If no packs appear, confirm the selected port is free and the cable is connected to the battery link bus. Auto discovery listens only on the chosen adapter and needs complete reports from each pack. A running app alone does not confirm traffic.

Once the checks pass, enable **Start on boot** and **Watchdog** if you want the app to keep running.

[Configuration reference](https://github.com/mneveroff/home-assistant-apps/blob/main/seplos/DOCS.md) · [Dashboard YAML](https://github.com/mneveroff/seplos-v3-rs485/blob/main/examples/dashboard.yaml)

## Manual installation

1. Open **Settings → Apps → Install app → ⋮ → Repositories**.
2. Paste `https://github.com/mneveroff/home-assistant-apps` and select **Add**.
   Skip this step if the repository is already listed.
3. Return to **Install app** and select **Seplos V3 USB (RS485)** under **Apps by @mneveroff**.
4. Continue with [Install the app](#2-install-the-app).
