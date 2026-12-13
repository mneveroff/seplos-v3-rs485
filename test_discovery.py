"""Synthetic Modbus responses only. No battery, serial adapter or broker required."""
import os
import pty
import struct
import unittest
from unittest.mock import patch

import seplos_mqtt as reader


def block(address, function, length):
    data = bytes([address, function, length]) + bytes(length)
    return data + struct.pack("<H", reader.crc16(data))


def report(address):
    return block(address, 4, 36) + block(address, 4, 52) + block(address, 1, 18)


@patch.object(reader, "PACKS", None)
class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.framer = reader.Framer()
        self.packs = {}

    def feed(self, data, timestamp=1):
        for frame in self.framer.feed(data):
            reader.decode(self.packs, frame, timestamp)

    def test_late_join_gaps_and_stale_readings(self):
        data = report(3)
        self.feed(data[:19])
        self.feed(data[19:-1])
        self.assertEqual(reader.detected_addresses(self.packs, 1), ())
        self.feed(data[-1:])
        seen = reader.detected_addresses(self.packs, 1)
        self.assertEqual(seen, (3,))
        now = reader.STALE + 2
        self.feed(report(1), now)
        seen = reader.detected_addresses(self.packs, now, seen)
        self.assertEqual(seen, (1, 3))
        self.assertIsNone(reader.pack_state(self.packs[3], now))
        ids = {d["device"]["identifiers"][0] for _, d in reader.disc_payloads(seen)}
        self.assertEqual(ids, {"seplos_stack", "seplos_pack1", "seplos_pack3"})

    def test_bad_checksum_and_incomplete_set(self):
        data = bytearray(report(2))
        data[-1] ^= 1
        self.feed(data)
        self.assertEqual(reader.detected_addresses(self.packs, 1), ())
        self.feed(block(2, 1, 18), reader.STALE + 2)
        self.assertEqual(reader.detected_addresses(self.packs, reader.STALE + 2), ())

    def test_receipt_time_tracks_oldest_required_block(self):
        self.feed(report(1), 1)
        self.feed(report(2), 5)
        self.feed(block(1, 4, 36), 7)
        states = {n: reader.pack_state(p, 8) for n, p in self.packs.items()}
        stack = reader.stack_state(states)
        self.assertEqual(stack["oldest_block_at"], "1970-01-01T00:00:01Z")
        states[1] = reader.pack_state(self.packs[1], 1 + reader.STALE)
        stack = reader.stack_state(states)
        self.assertEqual(stack["oldest_block_at"], "1970-01-01T00:00:05Z")
        self.assertEqual(stack["packs_reporting"], 1)

    def test_fixed_count_limits_addresses(self):
        with patch.object(reader, "PACKS", 2):
            self.feed(report(2) + report(3))
            self.assertEqual(set(self.packs), {2})
            self.assertEqual(reader.disc_payloads(), reader.disc_payloads((1, 2)))

    def test_configuration(self):
        self.assertIsNone(reader.configured_count("auto"))
        self.assertEqual(reader.configured_count("16"), 16)
        for value in ["", "0", "17", "2.5", "bogus"]:
            with self.assertRaises(ValueError):
                reader.configured_count(value)

    def test_read_only_pseudo_terminal(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        fd = reader.open_serial(os.ttyname(slave))
        self.addCleanup(os.close, fd)
        with self.assertRaises(OSError):
            os.write(fd, b"x")
        os.write(master, report(16))
        self.feed(os.read(fd, 4096))
        self.assertEqual(reader.detected_addresses(self.packs, 1), (16,))
