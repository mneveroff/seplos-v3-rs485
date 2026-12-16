# Seplos USB reader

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

## How it decodes

The byte stream is split into CRC-valid Modbus RTU frames.
Polls from the master are skipped, and replies are recognised by address, function and byte count:

| Frame | Seplos V3 block |
|---|---|
| fn 04, 36 bytes | PIA, 0x1000 × 18 (pack voltage, current, SOC, SOH, cycles, cell summary, temperatures, limits) |
| fn 04, 52 bytes | PIB, 0x1100 × 26 (16 cell voltages, 4 cell temperatures, ambient, MOSFET) |
| fn 01, 18 bytes | PIC, 0x1200 × 144 coils (state, alarms, protections, FETs, balancing) |

The register map follows Seplos's "SEPLOS-3.0 RS485 Modbus RTU" protocol document.
