# Seplos V3 battery monitoring for Home Assistant over USB (RS485)

[![HA apps release](https://img.shields.io/github/v/release/mneveroff/home-assistant-apps?include_prereleases&label=HA%20apps)](https://github.com/mneveroff/home-assistant-apps/releases)
[![App image builds](https://img.shields.io/github/actions/workflow/status/mneveroff/home-assistant-apps/images.yml?event=push&label=app%20images)](https://github.com/mneveroff/home-assistant-apps/actions/workflows/images.yml)
[![MIT licence](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)
[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-mneveroff-ea4aaa)](https://github.com/sponsors/mneveroff)

See each pack’s charge, power, temperature and cell voltages through one USB-to-RS485 cable.

[![Open Seplos V3 USB (RS485) in Home Assistant](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=b7fb3282_seplos_v3_passive_mqtt&repository_url=https%3A%2F%2Fgithub.com%2Fmneveroff%2Fhome-assistant-apps)

[Installation guide](#installation) · [Compatibility](#battery-compatibility) · [Dashboard YAML](examples/dashboard.yaml) · [Standalone Docker](#standalone-docker) · [HA Community](https://community.home-assistant.io/t/1039835)

![Four packs showing charge, power, temperature, cell spread and balancing from USB alone](docs/packs.png)

**Tested on four Fogstar Energy Stackable 5.12 kWh batteries.**
One cable supplied with the stack was enough to read all 64 cells.

The reader listens to the messages packs already exchange and publishes them through MQTT discovery.
It never polls the batteries.
A single pack that sends no traffic will give you no readings.

If this helped you, you can [sponsor me on GitHub](https://github.com/sponsors/mneveroff) or [buy me a pint](https://donate.stripe.com/dR6fZJ5Tu4yA2pq145).

## Installation

[Step-by-step installation with screenshots](docs/install/README.md)

Use **Home Assistant OS** with a running MQTT broker and the [MQTT integration](https://www.home-assistant.io/integrations/mqtt/).
If you need a broker, install **Mosquitto broker** from **Settings → Apps → Install app**, start it and confirm MQTT under **Settings → Devices & services**.

1. [Open Seplos V3 USB (RS485) in Home Assistant](https://my.home-assistant.io/redirect/supervisor_app/?app=b7fb3282_seplos_v3_passive_mqtt&repository_url=https%3A%2F%2Fgithub.com%2Fmneveroff%2Fhome-assistant-apps).
   If asked to add the repository, select **Add**.
2. Select **Install**.
   Leave the MQTT host blank if you use the Mosquitto app.
3. Connect the [USB-to-RS485 cable](#hardware) to the Home Assistant host. In **Configuration**, select the adapter that appeared when you plugged it in. Leave pack discovery on **auto**.
4. Save and start the app. Check **Log** for all expected packs, then open **Settings → Devices & services → MQTT** and look for **Battery** and **Battery pack N**.

[Manual installation](docs/install/README.md#manual-installation) · [Configuration guide](https://github.com/mneveroff/home-assistant-apps/blob/main/seplos/DOCS.md) · [Dashboard YAML](examples/dashboard.yaml)

## Stack and pack readings

Open **Battery** to see how many packs are online and how much energy is available.
Open an individual pack to check its alarms, balancing and cell voltages.
In this simulated four-pack example, the stack is charging at 1,712 W and pack 1 accounts for 439 W.

| Whole stack | One pack |
| --- | --- |
| <img src="docs/stack-sensors.png" width="320" alt="Battery device with four packs online and a maximum cell spread of 5 mV"> | <img src="docs/pack-sensors.png" width="320" alt="Battery pack 1 showing charge, power, cell voltages, temperatures and alarm status"> |

## Battery Stack Card

[Compare packs side by side](https://github.com/mneveroff/battery-stack-card) and expand the cell voltages when needed.
[Open the card in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mneveroff&repository=battery-stack-card&category=plugin) and add **Battery Stack Card** to your dashboard.
The card finds the default pack sensors automatically.
The sample YAML dashboard also works without the card.

## Battery compatibility

Look for a **Seplos BMS 3.0**, 16 cells in series (16S) and an active RS485 link **between packs**.
An inverter RS485 port alone tells you very little about that link.

| Battery or board | Status | Evidence |
| --- | --- | --- |
| [Fogstar Energy Stackable 48 V 5.12 kWh](https://www.fogstar.co.uk/products/fogstar-energy-stackable-5kwh-battery) | **Verified** | Four packs on one installation. The supplied cable received all three report types from addresses 1–4. |
| Seplos [Mason 280](https://seplos.com/seplos-mason-280ah-48v-diy-battery-kit.html) or [280L](https://seplos.com/seplos-mason-280ah-48v-diy-lifepo4-battery-kit.html) with a V3 board | **Untested candidate** | Check the fitted board revision and confirm the packs exchange the reports below. Mason kits vary. |
| Seplos B-48200-C (BMS16S200A-SP05B) | **Untested candidate** | [Another project](https://github.com/syssi/esphome-seplos-bms#supported-devices) reports V3 communication. Passive listening still needs a working pack link. |
| [NKON ESS Eco 51.2 V 16.1 kWh](https://www.nkon.nl/en/nkon-ess-eco-s-51-2v-16-1kwh-thuisbatterij.html) | **Untested candidate** | NKON specifies Seplos V3 and RS485. It does not document the inter-pack reports. The [ESS Pro](https://www.nkon.nl/en/nkon-ess-pro-51-2v-16-1kwh-thuisbatterij.html) listing leaves the BMS version unspecified. |

[DpunktS’s ESPHome reader](https://github.com/DpunktS/seplos_v3_sniffer) also listens for these reports on multi-pack Seplos V3 systems.
To verify a new model, check for Modbus RTU at 19,200 baud, 8N1, with addresses 1–16.
Each pack must send [three valid replies](#how-it-decodes) within the freshness window.
[Share the result](#reporting-another-model) if you try another stack.

Seplos V2, JK and JBD protocols are outside this reader’s scope.
Seplos V4 is unverified.
A separate JK balancer can coexist with the Seplos BMS, as on the tested Fogstar packs.

## Community reports

| Battery and BMS | Packs detected | Result | Report |
| --- | --- | --- | --- |
| No independent reports yet | | | |

[Report your setup](https://github.com/mneveroff/home-assistant-apps/issues/new?template=seplos-usb.yml) · [Browse all reports](https://github.com/mneveroff/home-assistant-apps/issues?q=is%3Aissue%20label%3Acompatibility%20label%3Aseplos-usb) · [Discuss on the HA forum](https://community.home-assistant.io/t/1039835)

I’ll add results here after checking the hardware details.
A report applies to the model and connection tested.

## Add inverter readings

![Unified dashboard with solar production, household demand, grid flow and four battery packs](docs/unified.png)

[Unified dashboard YAML](examples/unified.yaml) · [All four demo views](https://github.com/mneveroff/home-assistant-apps/tree/main/examples/demo)

Choose one source for the inverter readings.
The battery cards stay the same.

- **[E-Linter Direct](https://github.com/mneveroff/sunsynk-elinter-local)** supplies the solar, house and grid readings shown here through the stock logger on a Sunsynk SYNK-5K-SG04LP1.
  I tested the direct connection over Ethernet.
  The example uses its default entity IDs.
- **[KellerZA Sunsynk](https://github.com/kellerza/sunsynk)** reads a compatible inverter over RS485 Modbus and publishes to MQTT.
  Use the [Modbus dashboard YAML](examples/unified-modbus.yaml) for a single signed grid reading.
  It uses the `ss_` prefix and `sensor.ss_grid_ct_power` from the tested setup.
  Match the entity IDs to your installation and verify the sign against a known import or export.

## Home Assistant dashboard

[Download the three-view dashboard](examples/dashboard.yaml) or copy the raw YAML into the **Raw configuration editor** of a new, empty dashboard.
It uses built-in Home Assistant cards and the default MQTT entity IDs.
The example is for four packs and was tested on Home Assistant 2026.12.2.

- **Packs** shows which packs are contributing and how they share the load.
  Positive power means charging.
  A pack can still report data with both switches off.
  The online count requires at least one switch on, while available energy counts only packs with the discharge switch on.
  If a pack stops reporting, the stack totals cover only the remaining packs.
- **Cells** reads the 16 voltages from each spread sensor’s `cells` attribute.
  Arrows mark the lowest and highest cells within each pack, including ties.
  A lightning bolt marks each cell the BMS is balancing.
  You can leave the 64 individual cell sensors disabled.
- **Trends** compares the last 24 hours in five-minute intervals.
  Charge and power use averages, while spread and temperature use maxima so brief peaks remain visible.
  The charts fill in as Home Assistant records statistics.

For another stack size, change the expected count in the Packs header, add or remove pack sections under Packs and Cells, and adjust each chart’s entity list under Trends.

<details>
<summary>All 64 cells and a day of pack history</summary>

![Cell voltages in four numbered grids, with the lowest and highest readings marked](docs/cells.png)

![Pack charge, power, cell spread and hottest cell across a day](docs/trends.png)

</details>

## Why passive

On the tested stack, pack 1 is the Modbus master on the internal RS485 link bus.
It polls packs 2…N and broadcasts its own data blocks unasked.
Tools that poll the packs themselves have to become a second master on that bus, which risks collisions with pack 1.
They usually need the stack split off from the inverter, or a separate port.
Each pack’s readings are already on the wire every few seconds.

The reader opens the serial port with `O_RDONLY` and never writes to it.

## What you get

Per pack (device "Battery pack N"):

- Voltage, current, power, state of charge, state of health, cycles, remaining Ah.
- Highest and lowest cell voltage, cell spread (with all 16 cell voltages as attributes), and per-cell sensors (disabled by default).
- Cell max/min temperature, MOSFET and ambient temperature, the BMS's charge/discharge current limits.
- State (discharging / charging / floating / full / standby / off), alarm text, problem flag, charge/discharge switch state, balancing.

For the stack (device "Battery"):

- State of charge (capacity-weighted), power, charge and discharge power, current, voltage.
- Stored and available energy (kWh), packs online, worst cell spread, highest and lowest cell, problem flag.

A pack goes unavailable when its data is older than `STALE_AFTER` seconds.

## Automatic pack discovery

Choose the USB adapter connected to the battery stack and set `PACKS=auto`.
The reader listens only on that port.
An adapter ID identifies the USB chip, so it cannot tell a battery cable from another serial device.

Each address appears in Home Assistant once all three Seplos V3 data blocks have arrived with valid checksums within `STALE_AFTER` seconds.
Packs can join later and addresses can have gaps.
A pack that stops reporting stays visible as unavailable.
Discovery starts over whenever the reader restarts, so a silent pack cannot be counted at startup.
For a known stack with consecutive addresses, set a fixed count such as `PACKS=4` to expect addresses 1 through 4 even when one is missing.
The standalone default is four.

## Monitoring the feed

Subscribe to `seplos/status`, `seplos/stack/availability` and `seplos/packN/availability` for the connection, stack and individual packs (replace N with the address).
Require both connection and data availability to be online.
Compare `packs_reporting` in `seplos/stack/state` with the expected physical count even in automatic mode.
Home Assistant exposes the count as an attribute on `sensor.battery_packs_online`.
A green Problem indicator can coexist with a missing pack.

The stack and pack state messages include `oldest_block_at`, the UTC receipt time of the oldest required block still contributing to that reading.
Publishing unchanged data does not advance this timestamp.
For a 60-second stale timeout, check that the timestamp is present and less than 60 seconds old as well as checking the count.
A stalled monitor or a retained message after reconnect can otherwise hide a gap.
The optional Home Assistant timestamp sensors `sensor.battery_oldest_block_at` and `sensor.battery_pack1_oldest_block_at` are disabled by default to limit recorder writes.

Configure notifications in the system consuming these signals.
If upgrading a deployment with direct HTTP push monitoring, move those alerts to a subscriber before switching readers.
The reader no longer sends monitoring webhooks.

## Hardware

**Check the box before buying an adapter.**
The tested Fogstar stack came with a cable that connected a spare RS485 link port directly to a USB port on a Raspberry Pi.
No splicing or separate adapter was needed.

Look for a **USB-to-RS485 monitoring cable** with a USB plug at one end and an RJ45 plug at the other.
The adapter is built into the cable.
Linux recognised the supplied cable as a CH340 USB serial device (`1a86:7523`).
The short RJ45-to-RJ45 leads between batteries serve a different purpose and stay in place.

Use a spare **battery-to-battery RS485 port** on the stack and leave the inverter’s CAN connection alone.
The [Fogstar Stackable manual](https://cdn.shopify.com/s/files/1/1347/0997/files/5.12kWh_48V_Stackable_Manual_JUN26.pdf?v=1787668878#page=26) identifies the pack link ports as `RS485A` and `RS485B` in section 7.2.4.
Follow the manual’s power-down instructions before connecting cables.
The RJ45 sockets carry serial data, so keep them off your Ethernet network.

Box contents can vary.
If yours has no USB lead, ready-made cables are sold separately.
For example, [Fogstar lists RJ45-to-USB cables for Seplos Mason kits](https://www.fogstar.co.uk/products/rj45-to-usb-cable) with different V2 and V3 options.
Check the RS485 pinout for your exact battery and BMS revision before ordering.

## Standalone Docker

1. On the Docker host, run `ls -l /dev/serial/by-id/`.
   In [docker-compose.yml](docker-compose.yml), replace the host path before `:/dev/ttyBMS` with your adapter’s stable path.
   Check the device group with `stat -Lc '%g' /dev/serial/by-id/YOUR_ADAPTER`.
   If it differs from the example’s group 20, set `group_add` to the reported numeric group.
2. Configure MQTT in Home Assistant and create a broker user for the reader.
   From the repository root, create a private configuration file with `cp -n .env.example .env` and `chmod 600 .env`.
3. Edit `.env` and set the broker details and pack count.
   For example, a two-pack stack with addresses 1 and 2 uses the following settings.

```dotenv
MQTT_HOST=broker.example.org
MQTT_PORT=1883
MQTT_USER=seplos
MQTT_PASS=replace-me
PACKS=2
PUBLISH_INTERVAL=10
STALE_AFTER=60
```

4. Run `docker compose up -d --build`, then `docker compose logs --tail=30 seplos_bms`.
   Look for `listening (read-only)`, an MQTT connection and a list like `packs reporting: [1, 2]`.
   The addresses should match the physical stack.
5. Under **Settings → Devices & services → MQTT**, look for **Battery**, **Battery pack 1** and **Battery pack 2**.
   Compare each pack’s charge and voltage with its display.
   [Check the MQTT topics and reporting count](examples/README.md) if the devices appear without readings.

`PACK_MODEL` changes the displayed model only.
Use one reader per MQTT broker with the current fixed client ID, discovery IDs and `seplos/` topics.

### Optional: restart after unplugging the adapter

If the adapter is unplugged, Docker can't restart the container while the `/dev/serial/by-id/...` path is missing, so it stays down.
`host/` has a udev rule and a systemd unit that restart the container whenever the adapter is plugged in:

```sh
sudo cp host/99-seplos-bms.rules /etc/udev/rules.d/
sudo cp host/seplos-bms-replug.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo udevadm control --reload
```

Edit the vendor/product IDs in the rule if your adapter isn't a CH340 (`1a86:7523`).

## How it decodes

The byte stream is split into CRC-valid Modbus RTU frames.
Polls from the master are skipped, and replies are recognised by address, function and byte count:

| Frame | Seplos V3 block |
|---|---|
| fn 04, 36 bytes | PIA, 0x1000 × 18 (pack voltage, current, SOC, SOH, cycles, cell summary, temperatures, limits) |
| fn 04, 52 bytes | PIB, 0x1100 × 26 (16 cell voltages, 4 cell temperatures, ambient, MOSFET) |
| fn 01, 18 bytes | PIC, 0x1200 × 144 coils (state, alarms, protections, FETs, balancing) |

The register map follows Seplos's "SEPLOS-3.0 RS485 Modbus RTU" protocol document.

## Reporting another model

[Open the compatibility form](https://github.com/mneveroff/home-assistant-apps/issues/new?template=seplos-usb.yml) with the pack brand and exact model, BMS revision and firmware if known, number of packs, adapter chipset and which addresses reported.
Include whether the voltage, charge, direction of power and 16 cell readings agree with the pack displays.
Partial results help too.
Omit serials, QR codes, credentials, raw captures and photos of labels.

## Credits and related work

- [DpunktS/seplos_v3_sniffer](https://github.com/DpunktS/seplos_v3_sniffer) is an ESPHome component that sniffs the same bus.
  It was a useful reference while checking the register map.
  Use it if you'd rather run this on an ESP32 than on a Linux host.

## Support my work

If this project has helped you, you can [sponsor me on GitHub](https://github.com/sponsors/mneveroff), [buy me a pint via Stripe](https://donate.stripe.com/dR6fZJ5Tu4yA2pq145) or [donate with crypto](https://neveroff.dev/blog/2024-03-12-stripe-payment-link-file-download-with-email#support-me-directly).

If you're in the UK and already planning to switch to Octopus Energy, you can use [my referral link](https://share.octopus.energy/vivid-trumpet-837).
If your switch qualifies, both you and I receive account credit.

## Licence

[MIT](LICENSE)
