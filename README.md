# seplos-v3-passive-mqtt

A **listen-only** reader for stacks of Seplos BMS V3 battery packs.
A USB RS485 adapter is tapped onto the packs' internal link bus.
The service decodes the traffic that is already there and publishes it to Home Assistant over MQTT with discovery.

It never transmits, so it is safe next to an inverter that is already talking to the batteries.

Status: running on one installation (four 5.12 kWh packs with Seplos V3 BMSes behind a Sunsynk hybrid, December 2026).

## Why passive

In a multi-pack Seplos V3 stack, pack 1 is the Modbus master on the internal RS485 link bus.
It polls packs 2…N and broadcasts its own data blocks unasked.
Tools that poll the packs themselves have to become a second master on that bus, which risks collisions with pack 1.
They usually need the stack split off from the inverter, or a separate port.
Listening costs nothing: the data you'd ask for is already on the wire every few seconds.

The serial port is opened `O_RDONLY`, so the process cannot transmit at all.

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

## Hardware

- Any USB RS485 adapter works; this was built with a CH340-based one.
- Connect it to A/B of the packs' link bus (the RS485 ports used to chain the packs together), for example with a spare link port or a splitter.
- Bus settings: Modbus RTU, 19200 8N1. Check your pack's manual for the RJ45 pinout of the link port.
- Leave the adapter's termination resistor off, if it has a jumper for one: it is a tap, not an end of the bus.

## Setup

1. Find your adapter: `ls /dev/serial/by-id/`, and put that path in `docker-compose.yml`.
2. Create an MQTT user for it in Home Assistant.
3. `cp .env.example .env`, fill it in (set `PACKS` to your pack count), `chmod 600 .env`, then `docker compose up -d --build`.
4. Devices "Battery" and "Battery pack 1…N" appear under Settings → Devices & services → MQTT.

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

## Credits and related work

- [DpunktS/seplos_v3_sniffer](https://github.com/DpunktS/seplos_v3_sniffer) is an ESPHome component that sniffs the same bus.
  It was a useful reference while checking the register map.
  Use it if you'd rather run this on an ESP32 than on a Linux host.

## Licence

To be decided before this repository is made public.
