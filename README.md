# Seplos V3 battery monitoring for Home Assistant over USB (RS485)

[![HA apps release](https://img.shields.io/github/v/release/mneveroff/home-assistant-apps?include_prereleases&label=HA%20apps)](https://github.com/mneveroff/home-assistant-apps/releases)
[![Reader tests](https://img.shields.io/github/actions/workflow/status/mneveroff/seplos-v3-rs485/test.yml?branch=main&event=push&label=tests)](https://github.com/mneveroff/seplos-v3-rs485/actions/workflows/test.yml)
[![App image builds](https://img.shields.io/github/actions/workflow/status/mneveroff/home-assistant-apps/images.yml?event=push&label=app%20images)](https://github.com/mneveroff/home-assistant-apps/actions/workflows/images.yml)
[![MIT licence](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)
[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-mneveroff-ea4aaa)](https://github.com/sponsors/mneveroff)

See each pack’s charge, power, temperature and cell voltages through one USB-to-RS485 cable.
The Home Assistant app needs MQTT and traffic between packs.

[![Open Seplos V3 USB (RS485) in Home Assistant](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=b7fb3282_seplos_v3_passive_mqtt&repository_url=https%3A%2F%2Fgithub.com%2Fmneveroff%2Fhome-assistant-apps)

[Installation](#installation) · [Dashboard](#home-assistant-dashboard) · [Compatibility](#battery-compatibility) · [Standalone Docker](#standalone-docker) · [HA Community](https://community.home-assistant.io/t/1039835) · [Support](#support-my-work)

[![Four packs showing charge, power, temperature, cell spread and balancing from USB alone](docs/packs.png)](#home-assistant-dashboard)

**Tested on four Fogstar Energy Stackable 5.12 kWh batteries.**
One cable supplied with the stack was enough to read all 64 cells.

The reader listens to the messages packs already exchange and publishes them through MQTT discovery.
It never polls the batteries.
A single pack that sends no traffic will give you no readings.

## Installation

Use Home Assistant OS with a running [MQTT broker and integration](docs/install/README.md#1-open-the-app).
[Open Seplos V3 USB (RS485) in Home Assistant](https://my.home-assistant.io/redirect/supervisor_app/?app=b7fb3282_seplos_v3_passive_mqtt&repository_url=https%3A%2F%2Fgithub.com%2Fmneveroff%2Fhome-assistant-apps) and select **Install**.
If prompted, add the repository first.

1. In **Configuration**, select the adapter that appeared when you plugged in the [battery cable](#hardware).
   Leave **Number of battery packs** on **auto**.
2. Save and start the app.
   Check that **Log** lists the expected pack addresses.
3. Open **Settings → Devices & services → MQTT** and check for **Battery** and one device per pack.

[Setup with screenshots](docs/install/README.md) · [Manual installation](docs/install/README.md#manual-installation) · [All settings](https://github.com/mneveroff/home-assistant-apps/blob/main/seplos/DOCS.md)

## Home Assistant dashboard

Choose a [card for an existing dashboard](#battery-stack-card) or a [complete dashboard with three views](#full-dashboard-with-built-in-cards).

### Battery Stack Card

To compare packs on an existing dashboard, install the optional [Battery Stack Card](https://github.com/mneveroff/battery-stack-card).
It finds the default pack sensors automatically.
Select **Show cells** to compare individual voltages.

[<img src="https://raw.githubusercontent.com/mneveroff/battery-stack-card/main/docs/overview.png" alt="Battery Stack Card comparing charge, power and cell spread across four packs" width="640">](https://github.com/mneveroff/battery-stack-card#configure-sensors)

[![Open Battery Stack Card in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mneveroff&repository=battery-stack-card&category=plugin)

[Add the card to a dashboard](https://github.com/mneveroff/battery-stack-card#installation) · [Choose sensors manually](https://github.com/mneveroff/battery-stack-card#configure-sensors)

### Full dashboard with built-in cards

The example gives you three views on a new dashboard.
**Packs** shows how the batteries share the load, **Cells** highlights voltage differences and **Trends** charts the last 24 hours.
The YAML expects four packs and uses only built-in cards.

1. [Open the dashboard YAML](https://raw.githubusercontent.com/mneveroff/seplos-v3-rs485/main/examples/dashboard.yaml) and copy the whole file.
2. [Open Dashboards in Home Assistant](https://my.home-assistant.io/redirect/lovelace_dashboards/) and create a new empty dashboard.
3. On that dashboard, select **Edit → ⋮ → Raw configuration editor**, paste the YAML and save.

[Setup and pack count adjustments](https://github.com/mneveroff/home-assistant-apps/tree/main/examples#battery-dashboard) · [See cell and trend screenshots](examples/README.md#dashboard-views)

## Stack and pack readings

Open **Battery** to see how many packs are online and how much energy is available.
Open an individual pack to check its alarms, balancing and cell voltages.
In this simulated four-pack example, the stack is charging at 1,712 W and pack 1 accounts for 439 W.

| Whole stack | One pack |
| --- | --- |
| <img src="docs/stack-sensors.png" width="320" alt="Battery device with four packs online and a maximum cell spread of 5 mV"> | <img src="docs/pack-sensors.png" width="320" alt="Battery pack 1 showing charge, power, cell voltages, temperatures and alarm status"> |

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
[Share the result](#community-reports) if you try another stack.

Seplos V2, JK and JBD protocols are outside this reader’s scope.
Seplos V4 is unverified.
A separate JK balancer can coexist with the Seplos BMS, as on the tested Fogstar packs.

## Community reports

[Report your setup](https://github.com/mneveroff/home-assistant-apps/issues/new?template=seplos-usb.yml) · [Browse reports](https://github.com/mneveroff/home-assistant-apps/issues?q=is%3Aissue%20label%3Acompatibility%20label%3Aseplos-usb) · [HA Community](https://community.home-assistant.io/t/1039835)

I’ll add reviewed results to the [compatibility table](#battery-compatibility).
Partial results help too.
Leave out serial numbers, addresses, credentials and raw logs.

## Add inverter readings

Combine one primary Seplos reader with one inverter integration.
The example shows solar, home and grid power alongside four packs.

![Solar production, home demand, grid flow and four battery packs](docs/unified.png)

- For a **stock Sunsynk logger**, [install E-Linter Direct](https://github.com/mneveroff/sunsynk-elinter-local#installation) and [copy the combined YAML](https://raw.githubusercontent.com/mneveroff/sunsynk-elinter-local/main/examples/unified.yaml).
- For **wired Modbus**, [set up KellerZA Sunsynk](https://github.com/kellerza/sunsynk) and [copy the Modbus YAML](https://raw.githubusercontent.com/mneveroff/seplos-v3-rs485/main/examples/unified-modbus.yaml).
  Check the `ss_` prefix and the sign of `sensor.ss_grid_ct_power` against a known import or export.

[Install either dashboard](https://github.com/mneveroff/home-assistant-apps/tree/main/examples#install-a-dashboard) · [See all four demo views](https://github.com/mneveroff/home-assistant-apps/tree/main/examples/demo)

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

[Run the USB reader with Docker Compose](docs/standalone.md) on a host with access to the battery cable.
Use one reader per adapter and one primary publisher per broker.

## Automatic pack discovery

Automatic discovery starts over after each restart.
For a stack with consecutive addresses, set a fixed count to spot a missing pack at startup.
[How discovery works](docs/reader.md#automatic-pack-discovery) · [Pack and stack sensors](docs/reader.md#what-you-get)

## Monitoring the feed

Compare `packs_reporting` with the physical pack count even if **Problem** shows **OK**.
[Check availability and freshness](docs/reader.md#monitoring-the-feed) · [MQTT examples](examples/README.md#what-does-online-mean)

## How it decodes

The reader only listens to the link between packs.
[See the three report types](docs/reader.md#how-it-decodes) and [why the reader stays passive](docs/reader.md#why-passive).

## Credits and related work

- [DpunktS/seplos_v3_sniffer](https://github.com/DpunktS/seplos_v3_sniffer) is an ESPHome component that sniffs the same bus.
  It was a useful reference while checking the register map.
  Use it if you'd rather run this on an ESP32 than on a Linux host.

## Support my work

If you found this useful, you can [sponsor me](https://github.com/sponsors/mneveroff), [buy me a pint](https://donate.stripe.com/dR6fZJ5Tu4yA2pq145) or [see other ways to help](https://github.com/mneveroff/home-assistant-apps/blob/main/SUPPORT.md).

## Licence

[MIT](LICENSE)
