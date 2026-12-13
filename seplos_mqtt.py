#!/usr/bin/env python3
"""Passive Seplos BMS V3 link-bus listener -> MQTT (Home Assistant discovery).

The serial port is a tap on the packs' internal RS485 link bus, where pack 1 is
the live Modbus master (19200 8N1).  The reader opens it with O_RDONLY:
any write would collide with the master's polls.

Frames are recognised by CRC and keyed by (address, function, byte count):
  fn04 36 bytes -> PIA 0x1000 x18   fn04 52 bytes -> PIB 0x1100 x26
  fn01 18 bytes -> PIC 0x1200 x144 coils
Pack 1 broadcasts its own blocks unasked; packs 2..N answer pack 1's polls.
Register map: Seplos "SEPLOS-3.0 RS485 Modbus RTU" protocol document.
"""
import json, os, select, struct, sys, termios, threading, time, urllib.parse, urllib.request

import paho.mqtt.client as mqtt

SERIAL = os.environ.get("SERIAL", "/dev/ttyBMS")
MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_USER = os.environ.get("MQTT_USER")
MQTT_PASS = os.environ.get("MQTT_PASS")
KUMA_URL = os.environ.get("KUMA_PUSH_URL", "")  # http://host:3001/api/push/<token>


def configured_count(value):
    if value.lower() == "auto":
        return None
    if not value.isdecimal() or not 1 <= int(value) <= 16:
        raise ValueError("PACKS must be auto or a number from 1 to 16")
    return int(value)


PACKS = configured_count(os.environ.get("PACKS", "4"))
PACK_MODEL = os.environ.get("PACK_MODEL", "Seplos BMS V3")
PUB_EVERY = float(os.environ.get("PUBLISH_INTERVAL", "10"))
STALE = float(os.environ.get("STALE_AFTER", "60"))
KUMA_EVERY = 60.0
BASE = "seplos"
DISC = "homeassistant"

# ---------------------------------------------------------------- bit tables
TB02 = ["cell high voltage alarm", "cell over voltage protection", "cell low voltage alarm",
        "cell under voltage protection", "pack high voltage alarm", "pack over voltage protection",
        "pack low voltage alarm", "pack under voltage protection"]
TB03 = ["charge high temp alarm", "charge over temp protection", "charge low temp alarm",
        "charge under temp protection", "discharge high temp alarm", "discharge over temp protection",
        "discharge low temp alarm", "discharge under temp protection"]
TB04 = ["high ambient temp alarm", "over ambient temp protection", "low ambient temp alarm",
        "under ambient temp protection", "high power temp alarm", "over power temp protection",
        None, None]  # bit6 = cell low-temp heating (state, not a problem)
TB05 = ["charge current alarm", "charge over current protection", "charge 2nd-level current protection",
        "discharge current alarm", "discharge over current protection",
        "discharge 2nd-level over current protection", "output short circuit protection", None]
TB16 = ["output short latch-up", None, "2nd charge latch-up", "2nd discharge latch-up", None, None, None, None]
TB06 = [None, None, "SOC alarm", "SOC protection", "cell difference alarm", None, None, None]
TB15 = ["NTC fault", "AFE fault", "charge MOSFET fault", "discharge MOSFET fault", "cell fault",
        "break line fault", "key fault", "aerosol alarm"]
STATES = ["discharging", "charging", "floating", "full", "standby", "off"]  # TB09 bit order


def bits(byte, names):
    return [n for i, n in enumerate(names) if n and byte >> i & 1]


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def kelvin(v):
    return round(v / 10 - 273.15, 1)


# ---------------------------------------------------------------- serial (read-only)
def open_serial(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)  # read-only: cannot transmit
    a = termios.tcgetattr(fd)
    a[0] = 0                                        # iflag: raw
    a[1] = 0                                        # oflag
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[3] = 0                                        # lflag: raw
    a[4] = a[5] = termios.B19200
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIFLUSH)
    return fd


class Framer:
    """Splits the byte stream into CRC-valid Modbus RTU frames."""

    def __init__(self):
        self.buf = bytearray()

    def feed(self, data):
        self.buf += data
        out = []
        while len(self.buf) >= 5:
            b = self.buf
            a, f = b[0], b[1]
            if not (1 <= a <= 16 and f in (1, 4)):
                del b[0]
                continue
            if len(b) >= 8 and crc16(b[:6]) == struct.unpack("<H", b[6:8])[0]:
                del b[:8]                            # a poll from the master: skip
                continue
            n = b[2]
            ln = 5 + n
            if len(b) < ln:
                if len(b) > 300:
                    del b[0]
                    continue
                break                                # wait for the rest
            if crc16(b[:ln - 2]) == struct.unpack("<H", b[ln - 2:ln])[0]:
                out.append(bytes(b[:ln]))
                del b[:ln]
            else:
                del b[0]
        return out


# ---------------------------------------------------------------- decoding
def decode(packs, fr, now):
    a, f, n = fr[0], fr[1], fr[2]
    body = fr[3:3 + n]
    if not 1 <= a <= (PACKS or 16):
        return
    p = packs.setdefault(a, {})
    if f == 4 and n == 36:
        r = struct.unpack(">18H", body)
        cur = struct.unpack(">h", body[2:4])[0] / 100
        v = r[0] / 100
        p["pia"] = {
            "voltage": v, "current": cur, "power": round(v * cur),
            "remaining_ah": r[2] / 100, "capacity_ah": r[3] / 100,
            "discharged_total_ah": r[4] * 10,
            "soc": r[5] / 10, "soh": r[6] / 10, "cycles": r[7],
            "cell_avg_v": r[8] / 1000, "temp_avg": kelvin(r[9]),
            "cell_max_v": r[10] / 1000, "cell_min_v": r[11] / 1000,
            "cell_delta_mv": r[10] - r[11],
            "temp_max": kelvin(r[12]), "temp_min": kelvin(r[13]),
            "max_discharge_a": r[15], "max_charge_a": r[16],
        }
        p["t_pia"] = now
    elif f == 4 and n == 52:
        r = struct.unpack(">26H", body)
        p["pib"] = {
            "cells": [x / 1000 for x in r[0:16]],
            "cell_temps": [kelvin(x) for x in r[16:20]],
            "temp_env": kelvin(r[24]), "temp_power": kelvin(r[25]),
        }
        p["t_pib"] = now
    elif f == 1 and n == 18:
        c = body
        low = c[0] | c[1] << 8
        high = c[2] | c[3] << 8
        bal = c[6] | c[7] << 8
        st = [s for i, s in enumerate(STATES) if c[8] >> i & 1]
        alarms = (bits(c[9], TB02) + bits(c[10], TB03) + bits(c[11], TB04) + bits(c[12], TB05)
                  + bits(c[13], TB16) + bits(c[14], TB06) + bits(c[17], TB15))
        p["pic"] = {
            "state": st[0] if st else "unknown",
            "discharge_fet": bool(c[15] & 1), "charge_fet": bool(c[15] & 2),
            "current_limit_fet": bool(c[15] & 4), "heating": bool(c[15] & 8),
            "balancing": bool(bal), "balancing_cells": [i + 1 for i in range(16) if bal >> i & 1],
            "cells_low": [i + 1 for i in range(16) if low >> i & 1],
            "cells_high": [i + 1 for i in range(16) if high >> i & 1],
            "alarms": alarms,
            "protection": any("protection" in x or "fault" in x or "latch" in x for x in alarms),
            "raw": c.hex(),
        }
        p["t_pic"] = now


def pack_state(p, now):
    if not all(k in p and now - p[k] < STALE for k in ("t_pia", "t_pib", "t_pic")):
        return None
    s = dict(p["pia"])
    s.update(p["pib"])
    s.update({k: v for k, v in p["pic"].items() if k != "raw"})
    s["alarm_text"] = ", ".join(s["alarms"]) if s["alarms"] else "none"
    s["problem"] = s["protection"] or s["state"] == "off"   # warnings alone (e.g. cell high near full) are not problems
    s["raw_pic"] = p["pic"]["raw"]
    return s


def stack_state(states):
    live = [s for s in states.values() if s]
    if not live:
        return None
    cap = sum(s["capacity_ah"] for s in live) or 1
    return {
        "packs_reporting": len(live),
        "packs_online": sum(1 for s in live if s["discharge_fet"] or s["charge_fet"]),
        "packs_off": [n for n, s in states.items() if s and s["state"] == "off"],
        "voltage": round(sum(s["voltage"] for s in live) / len(live), 2),
        "current": round(sum(s["current"] for s in live), 2),
        "power": sum(s["power"] for s in live),
        "charge_power": max(0, sum(s["power"] for s in live)),
        "discharge_power": max(0, -sum(s["power"] for s in live)),
        "soc": round(sum(s["soc"] * s["capacity_ah"] for s in live) / cap, 1),
        "remaining_kwh": round(sum(s["remaining_ah"] * s["voltage"] for s in live) / 1000, 2),
        "available_kwh": round(sum(s["remaining_ah"] * s["voltage"] for s in live
                                   if s["discharge_fet"]) / 1000, 2),
        "cell_delta_max_mv": max(s["cell_delta_mv"] for s in live),
        "cell_max_v": max(s["cell_max_v"] for s in live),
        "cell_min_v": min(s["cell_min_v"] for s in live),
        "problem": any(s["problem"] for s in live),
    }


# ---------------------------------------------------------------- HA discovery
def S(key, name, unit=None, dc=None, sc="measurement", prec=None, icon=None, en=True, attrs=False, cat=None):
    return dict(key=key, name=name, unit=unit, dc=dc, sc=sc, prec=prec, icon=icon, en=en, attrs=attrs, cat=cat)


PACK_SENSORS = [
    S("voltage", "Voltage", "V", "voltage", prec=2),
    S("current", "Current", "A", "current", prec=2),
    S("power", "Power", "W", "power", prec=0),
    S("soc", "State of charge", "%", "battery", prec=1),
    S("soh", "State of health", "%", None, prec=1, icon="mdi:battery-heart-variant", cat="diagnostic"),
    S("cycles", "Cycles", None, None, sc="total_increasing", icon="mdi:battery-sync", cat="diagnostic"),
    S("remaining_ah", "Remaining capacity", "Ah", None, prec=2, icon="mdi:battery-medium"),
    S("cell_max_v", "Cell max voltage", "V", "voltage", prec=3),
    S("cell_min_v", "Cell min voltage", "V", "voltage", prec=3),
    S("cell_delta_mv", "Cell voltage spread", "mV", "voltage", prec=0, attrs=True),
    S("temp_max", "Cell temperature max", "°C", "temperature", prec=1),
    S("temp_min", "Cell temperature min", "°C", "temperature", prec=1),
    S("temp_power", "MOSFET temperature", "°C", "temperature", prec=1, cat="diagnostic"),
    S("temp_env", "Ambient temperature", "°C", "temperature", prec=1, cat="diagnostic"),
    S("max_discharge_a", "Discharge limit", "A", "current", prec=0, cat="diagnostic"),
    S("max_charge_a", "Charge limit", "A", "current", prec=0, cat="diagnostic"),
    S("state", "State", None, "enum", sc=None, icon="mdi:battery-sync-outline"),
    S("alarm_text", "Alarms", None, None, sc=None, icon="mdi:alert-outline", attrs=True),
]
PACK_BINARY = [
    ("problem", "Problem", "problem"),
    ("charge_fet", "Charge switch", "power"),
    ("discharge_fet", "Discharge switch", "power"),
    ("balancing", "Balancing", None),
]
STACK_SENSORS = [
    S("soc", "State of charge", "%", "battery", prec=1),
    S("power", "Power", "W", "power", prec=0),
    S("charge_power", "Charge power", "W", "power", prec=0),
    S("discharge_power", "Discharge power", "W", "power", prec=0),
    S("current", "Current", "A", "current", prec=2),
    S("voltage", "Voltage", "V", "voltage", prec=2),
    S("remaining_kwh", "Stored energy", "kWh", "energy_storage", prec=2),
    S("available_kwh", "Available energy", "kWh", "energy_storage", prec=2),
    S("packs_online", "Packs online", None, None, prec=0, icon="mdi:battery-check", attrs=True),
    S("cell_delta_max_mv", "Worst cell spread", "mV", "voltage", prec=0),
    S("cell_max_v", "Highest cell", "V", "voltage", prec=3),
    S("cell_min_v", "Lowest cell", "V", "voltage", prec=3),
]


def detected_addresses(packs, now, known=()):
    """Only a complete, fresh set of three blocks identifies a new pack."""
    fresh = {n for n, p in packs.items() if pack_state(p, now) is not None}
    return tuple(sorted(fresh.union(known)))


def disc_payloads(addresses=None):
    if addresses is None:
        addresses = range(1, (PACKS or 0) + 1)
    out = []
    avail = [{"topic": f"{BASE}/status"}]

    def dev(ident, name, model):
        return {"identifiers": [ident], "name": name, "manufacturer": "Seplos", "model": model}

    def sensor(uid, obj, name, st, s, device, avail_list, kind="pack"):
        c = {"name": name, "unique_id": uid, "default_entity_id": f"sensor.{obj}", "state_topic": st,
             "value_template": "{{ value_json.%s }}" % s["key"], "availability": avail_list,
             "availability_mode": "all", "device": device}
        if s["unit"]: c["unit_of_measurement"] = s["unit"]
        if s["dc"]: c["device_class"] = s["dc"]
        if s["sc"]: c["state_class"] = s["sc"]
        if s["prec"] is not None: c["suggested_display_precision"] = s["prec"]
        if s["icon"]: c["icon"] = s["icon"]
        if s["cat"]: c["entity_category"] = s["cat"]
        if not s["en"]: c["enabled_by_default"] = False
        if s["dc"] == "enum": c["options"] = STATES + ["unknown"]
        if s["attrs"]:
            c["json_attributes_topic"] = st
            c["json_attributes_template"] = (
                "{{ {'cells': value_json.cells, 'balancing_cells': value_json.balancing_cells,"
                " 'cells_high': value_json.cells_high, 'cells_low': value_json.cells_low,"
                " 'alarms': value_json.alarms, 'raw_pic': value_json.raw_pic} | tojson }}"
                if kind == "pack" else "{{ {'packs_off': value_json.packs_off,"
                " 'packs_reporting': value_json.packs_reporting} | tojson }}")
        return c

    for n in addresses:
        device = dev(f"seplos_pack{n}", f"Battery pack {n}", PACK_MODEL)
        st = f"{BASE}/pack{n}/state"
        al = avail + [{"topic": f"{BASE}/pack{n}/availability"}]
        for s in PACK_SENSORS:
            out.append((f"{DISC}/sensor/seplos_pack{n}/{s['key']}/config",
                        sensor(f"seplos_pack{n}_{s['key']}", f"battery_pack{n}_{s['key']}",
                               s["name"], st, s, device, al)))
        for i in range(16):
            s = S(f"cells[{i}]", f"Cell {i + 1:02d}", "V", "voltage", prec=3, en=False, cat="diagnostic")
            c = sensor(f"seplos_pack{n}_cell{i + 1:02d}", f"battery_pack{n}_cell{i + 1:02d}",
                       s["name"], st, s, device, al)
            out.append((f"{DISC}/sensor/seplos_pack{n}/cell{i + 1:02d}/config", c))
        for key, name, dc in PACK_BINARY:
            c = {"name": name, "unique_id": f"seplos_pack{n}_{key}", "default_entity_id": f"binary_sensor.battery_pack{n}_{key}",
                 "state_topic": st, "value_template": "{{ 'ON' if value_json.%s else 'OFF' }}" % key,
                 "availability": al, "availability_mode": "all", "device": device}
            if dc: c["device_class"] = dc
            if key == "problem":
                c["json_attributes_topic"] = st
                c["json_attributes_template"] = "{{ {'alarms': value_json.alarms, 'state': value_json.state} | tojson }}"
            out.append((f"{DISC}/binary_sensor/seplos_pack{n}/{key}/config", c))

    device = dev("seplos_stack", "Battery", f"{len(addresses)} x {PACK_MODEL} (passive link-bus tap)")
    st = f"{BASE}/stack/state"
    al = avail + [{"topic": f"{BASE}/stack/availability"}]
    for s in STACK_SENSORS:
        out.append((f"{DISC}/sensor/seplos_stack/{s['key']}/config",
                    sensor(f"seplos_stack_{s['key']}", f"battery_{s['key']}", s["name"], st, s, device, al,
                           kind="stack")))
    c = {"name": "Problem", "unique_id": "seplos_stack_problem", "default_entity_id": "binary_sensor.battery_problem",
         "state_topic": st, "value_template": "{{ 'ON' if value_json.problem else 'OFF' }}",
         "device_class": "problem", "availability": al, "availability_mode": "all", "device": device,
         "json_attributes_topic": st,
         "json_attributes_template": "{{ {'packs_off': value_json.packs_off} | tojson }}"}
    out.append((f"{DISC}/binary_sensor/seplos_stack/problem/config", c))
    return out


# ---------------------------------------------------------------- main
def log(*a):
    print(time.strftime("%Y-%m-%dT%H:%M:%S"), *a, flush=True)


def main():
    fd = open_serial(SERIAL)
    log("listening (read-only) on", SERIAL)

    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="seplos-bms-feed")
    if MQTT_USER:
        cli.username_pw_set(MQTT_USER, MQTT_PASS)
    cli.will_set(f"{BASE}/status", "offline", qos=1, retain=True)

    addresses = tuple(range(1, (PACKS or 0) + 1))
    if PACKS is None:
        log("waiting for complete Seplos V3 reports on the selected port")

    reconnect = threading.Event()
    rediscover = threading.Event()

    def send_discovery():
        if not addresses:
            return
        for topic, payload in disc_payloads(addresses):
            cli.publish(topic, json.dumps(payload), qos=1, retain=True)
        log("discovery published")

    def on_connect(c, userdata, flags, rc, props=None):
        log("mqtt connected rc", rc)
        if not rc.is_failure:
            c.subscribe(f"{DISC}/status")
            reconnect.set()

    def on_message(c, userdata, msg):
        if msg.topic == f"{DISC}/status" and msg.payload == b"online":
            rediscover.set()                         # HA restarted

    avail_prev = {}
    cli.on_connect = on_connect
    cli.on_message = on_message
    cli.reconnect_delay_set(2, 60)
    cli.connect_async(MQTT_HOST, MQTT_PORT, keepalive=60)
    cli.loop_start()

    framer, packs = Framer(), {}
    frames = 0
    last_pub = last_kuma = 0.0
    last_note = time.time() - 3540
    while True:
        r, _, _ = select.select([fd], [], [], 1.0)
        now = time.time()
        if r:
            data = os.read(fd, 4096)                 # OSError on unplug -> exit -> docker restarts
            if not data:
                raise SystemExit("serial EOF")
            for fr in framer.feed(data):
                decode(packs, fr, now)
                frames += 1
        # Keep address changes and retained MQTT updates on the reader thread.
        if reconnect.is_set():
            reconnect.clear()
            # In auto mode a previously discovered pack may be absent at boot.
            for n in range(1, (PACKS or 16) + 1):
                cli.publish(f"{BASE}/pack{n}/availability", "offline", qos=1, retain=True)
            cli.publish(f"{BASE}/stack/availability", "offline", qos=1, retain=True)
            avail_prev.clear()
            cli.publish(f"{BASE}/status", "online", qos=1, retain=True)
            rediscover.set()
            last_pub = 0
        if now - last_pub >= PUB_EVERY or rediscover.is_set():
            last_pub = now
            if PACKS is None:
                detected = detected_addresses(packs, now, addresses)
                if detected != addresses:
                    addresses = detected
                    log("detected Seplos V3 pack addresses:", list(addresses))
                    rediscover.set()
            if rediscover.is_set():
                rediscover.clear()
                if cli.is_connected():
                    send_discovery()
            states = {n: pack_state(packs.get(n, {}), now) for n in addresses}
            for n, s in states.items():
                av = "online" if s else "offline"
                if avail_prev.get(n) != av:
                    cli.publish(f"{BASE}/pack{n}/availability", av, qos=1, retain=True)
                    avail_prev[n] = av
                if s:
                    cli.publish(f"{BASE}/pack{n}/state", json.dumps(s), qos=0, retain=True)
            stk = stack_state(states)
            av = "online" if stk else "offline"
            if avail_prev.get("stack") != av:
                cli.publish(f"{BASE}/stack/availability", av, qos=1, retain=True)
                avail_prev["stack"] = av
            if stk:
                cli.publish(f"{BASE}/stack/state", json.dumps(stk), qos=0, retain=True)
            if KUMA_URL and now - last_kuma >= KUMA_EVERY:
                last_kuma = now
                ok = bool(stk) and cli.is_connected()
                msg = (f"{stk['packs_reporting']} packs, {stk['packs_online']} online, SOC {stk['soc']}%, "
                       f"{stk['power']} W" if stk else "no fresh battery data")
                if not cli.is_connected():
                    msg += "; MQTT disconnected"
                q = urllib.parse.urlencode({"status": "up" if ok else "down", "msg": msg, "ping": ""})
                try:
                    urllib.request.urlopen(f"{KUMA_URL}?{q}", timeout=10).read()
                except Exception as e:
                    log("kuma push failed:", e)
            if now - last_note >= 3600:
                last_note = now
                log(f"{frames} frames decoded so far; packs reporting:",
                    [n for n, s in states.items() if s])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
