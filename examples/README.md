# Seplos USB examples

[Choose a dashboard](../README.md#home-assistant-dashboard) · [Copy the YAML](https://raw.githubusercontent.com/mneveroff/seplos-v3-rs485/main/examples/dashboard.yaml) · [Install the dashboard](https://github.com/mneveroff/home-assistant-apps/tree/main/examples#install-a-dashboard)

## Dashboard views

The [Packs view](../docs/packs.png) shows how the batteries share the load.
The Cells view marks the highest and lowest cells, including ties, and flags balancing cells.
It reads the spread sensor’s attributes, so you can leave the individual cell sensors disabled.

![Cell voltages in four numbered grids](../docs/cells.png)

Trends shows the last 24 hours in five-minute intervals.
Charge and power use averages.
Temperature and spread use maxima to show short peaks.
Allow time for Home Assistant to record statistics.

![Charge, power, cell spread and temperature over a day](../docs/trends.png)

## Reading a Seplos stack

These MQTT examples use two fictional packs and the default topics.

## What does “online” mean?

In Home Assistant’s MQTT integration, listen to `seplos/#`.
Start with `seplos/status` and `seplos/stack/availability`.
Both should say `online` before you use the retained state.

Suppose both packs report 50 Ah remaining at 52 V and pack 2 is switched off.
The following fields from `seplos/stack/state` show why the amount available for discharge is only half the stored energy.

```json
{
  "packs_reporting": 2,
  "packs_online": 1,
  "packs_off": [2],
  "remaining_kwh": 5.2,
  "available_kwh": 2.6,
  "problem": true
}
```

| What happened | Reporting | Online | What you will see |
| --- | ---: | ---: | --- |
| Both packs reporting with both switches on | 2 | 2 | All 5.2 kWh counted as available by the reader. |
| Pack 2 reports its state as off with both switches off | 2 | 1 | Pack 2 remains visible, with a problem flag. |
| Pack 2 stops reporting and its readings expire | 1 | 1 | Its energy disappears from both totals. Stack Problem can return to OK. |
| Neither pack has fresh data | 0 | — | Stack availability goes offline. The broker may still retain the last JSON message. |

A pack counts as online when either its charge or discharge switch is on.
Only the discharge switch qualifies its stored energy for `available_kwh`.
This estimate uses pack voltage × remaining Ah and does not subtract inverter reserves or conversion losses.

## Check a single pack

On `seplos/pack1/state`, a 52 V pack taking 10 A might report this subset of fields.

```json
{
  "state": "charging",
  "voltage": 52.0,
  "current": 10.0,
  "power": 520,
  "cell_delta_mv": 8,
  "balancing_cells": [6],
  "alarm_text": "none"
}
```

Positive power means charging.
Cell numbers start at 1.
In Home Assistant, `sensor.battery_pack1_cell_delta_mv` carries the `cells` and `balancing_cells` attributes even when the individual cell sensors are disabled.
The BMS can report a warning without setting Problem, so check `sensor.battery_pack1_alarm_text` too.

## Show the missing pack in Home Assistant

Paste this in **Developer Tools → Template**.
Set `expected` to the same number as `PACKS`.
This checks the state entity for each expected address, including entities that have never appeared.

```jinja
{% set expected = 2 %}
{% for n in range(1, expected + 1) %}
  {% set entity = 'sensor.battery_pack' ~ n ~ '_state' %}
  Pack {{ n }}: {{ states(entity) if has_value(entity) else 'no current state' }}
{% endfor %}
```

If pack 2 shows `off`, it is communicating.
If it shows `no current state`, check `seplos/pack2/availability` and the reporting list in the container logs.
The reader publishes every 10 seconds by default and requires all three blocks per pack to be less than 60 seconds old.
A rising overall frame count alone cannot confirm all packs are reporting.
