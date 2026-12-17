r"""Run with .venv\Scripts\python.exe app/test_parity.py. No HID import."""
from dataclasses import replace
from hashlib import sha256
from struct import unpack_from
import unittest
import gzip
from pathlib import Path

import driver

GET = bytes.fromhex("A1 01 07 03 01 00 10 00")
SET = bytes.fromhex("21 09 07 03 01 00 08 00")
RANGES = ((32131, 35561), (42253, 45417), (47447, 50611))


def capture(times=None):
    path = driver.ROOT / "g5_capture.pcapng"
    if not path.exists():
        # Public fixture keeps only G5 transfers and relative timings.
        # Reconstruct synthetic request IDs for each request/completion pair.
        data = Path(__file__).with_name("g5-transfers.txt.gz").read_bytes()
        if sha256(data).hexdigest() != "ab3197b7953080ca8a16c816f0fd7aa9644044f6285b3598c29590d69ce6e02e":
            raise ValueError("Wrong G5 fixture")
        packets = {}
        for i, row in enumerate(gzip.decompress(data).decode("ascii").splitlines()):
            number, elapsed, header, payload = row.split(" ")
            prefix = b"\x1c\x00" + (i // 2).to_bytes(8, "little") + bytes(6)
            packets[int(number)] = prefix + bytes.fromhex(header + payload)
            if times is not None:
                times[int(number)] = int(elapsed)
        return packets
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != "62a7de1dfc48676ad943f200b3e888cb4bfe217774246ea57b6927a615752d1a":
        raise ValueError("Wrong capture")
    offset = number = 0
    packets = {}
    while offset < len(raw):
        kind, size = unpack_from("<II", raw, offset)
        if kind == 6:  # Enhanced Packet Block
            number += 1
            length, = unpack_from("<I", raw, offset + 20)
            p = raw[offset + 28:offset + 28 + length]
            # USBPcap control transfers on bus 3, address 2.
            if p[17:21] == b"\x03\x00\x02\x00" and p[22] == 2:
                packets[number] = p
                if times is not None:
                    high, low = unpack_from("<II", raw, offset + 12)
                    times[number] = (high << 32) | low
        offset += size
    return packets


class Recorder:
    def __init__(self, reply):
        self.reply = reply
        self.events = []

    def get_feature_report(self, report_id, length):
        self.events.append(("GET", report_id, length))
        return self.reply

    def send_feature_report(self, payload):
        self.events.append(payload)
        return len(payload)


class Parity(unittest.TestCase):
    def test_bursts(self):
        packets = capture()
        first = driver.Config()
        second = replace(first, hz=1000)
        third = replace(second, stages=(1200, 2000, 3200, 4800, 8000, 12800), active=4)
        for burst, (config, (start, end)) in enumerate(
                zip((first, second, third), RANGES, strict=True), 1):
            with self.subTest(burst=burst):
                self.assertEqual(packets[start][28:], GET)
                reply = packets[start+1][28:]
                requests = [(n, p[28:]) for n, p in packets.items()
                            if start < n <= end and p[16] == 0 and p[21] == 0 and p[27] == 0]
                self.assertEqual(len(requests), 753)
                self.assertEqual((requests[0][0], requests[-1][0]), (start+2, end))
                fake = Recorder(reply)
                waits = []
                driver._transfer(fake, config, delay=waits.append)
                self.assertEqual(len(fake.events), 754)
                self.assertEqual(fake.events.pop(0), ("GET", 7, 16))
                self.assertEqual(len(waits), 752)
                self.assertEqual(waits[-1], 0.016)
                self.assertEqual(waits.count(0.015837), 27)
                self.assertEqual(waits.count(0.000123), 670)
                self.assertEqual(waits.count(0.000210), 26)
                for (number, request), frame in zip(requests, fake.events, strict=True):
                    self.assertEqual(SET + frame, request, f"USBPcap frame {number}")
                print(f"Burst {burst} PASS  753/753 SET_REPORT payloads", flush=True)

    def test_edit_boundaries(self):
        def image(cfg):
            return {base+i: b for base, data in driver.segments(cfg)
                    for i, b in enumerate(data)}

        original = image(driver.Config())
        edited = driver.Config(stages=(200, 12800)*3, active=5, enabled=32,
                               hz=125, buttons=tuple(range(9)), brightness=1,
                               dpi_colors=((255, 222, 0),)*6,
                               led_colors=((22, 169, 255),)*7)
        result = image(edited)
        self.assertEqual(original.keys(), result.keys())
        allowed = {**dict.fromkeys(range(8, 17), 31), 0x13: 63, 0x18: 7,
                   0x19: 63, 0x1E: 7, 0x3E: 255, 0x3F: 127,
                   **dict.fromkeys(range(0x15, 0x18), 255),
                   **dict.fromkeys(range(0x20, 0x32), 255)}
        for addr, old in original.items():
            self.assertEqual((old ^ result[addr]) & ~allowed.get(addr, 0), 0, hex(addr))
        self.assertEqual(bytes(result[i] for i in range(32, 50)), bytes.fromhex("FD ED DF")*6)
        self.assertEqual((result[62], result[63]), (0xFE, 0x6D))
        self.assertEqual((result[19], result[24], result[25]), (42, 29, 32))
        self.assertEqual((result[8], result[12], result[16]), (32, 36, 8))
        for hz, code in [(125, 7), (250, 3), (500, 1), (1000, 0)]:
            self.assertEqual(image(driver.Config(hz=hz))[30], code)

    def test_lighting_transfer(self):
        for mode, expected in {"DPI Breathing": 0x85, "Cycle Breathing": 0x95,
                               "Constant": 0xA5, "Neon": 0xE5, "Ambilight": 0xF5,
                               "Response": 0x9D, "LED Off": 0xA7}.items():
            cfg = driver.Config(mode=mode, speed=6)
            self.assertEqual(dict(driver.segments(cfg))[7][0x15], expected)
            fake = Recorder(bytes([7]) + bytes(15))
            driver._transfer(fake, cfg, delay=lambda _: None)
            self.assertEqual(fake.events[1:], list(driver.reports(cfg)))
            self.assertEqual([i for i, (a, b) in enumerate(zip(
                driver.reports(driver.Config()), fake.events[1:])) if a != b], [25])

    def test_reject_invalid(self):
        for kwargs in (dict(enabled=0), dict(enabled=2), dict(active=6),
                       dict(stages=(2200,)*6), dict(buttons=(29,)*9),
                       dict(speed=7), dict(brightness=0), dict(hz=8000),
                       dict(led_colors=((256, 0, 0),)*7)):
            with self.assertRaises(ValueError):
                driver.reports(driver.Config(**kwargs))
        fake = Recorder(bytes(8))
        with self.assertRaises(OSError):
            driver._transfer(fake, driver.Config())
        self.assertEqual(fake.events, [("GET", 7, 16)])


if __name__ == "__main__":
    unittest.main(verbosity=2)


