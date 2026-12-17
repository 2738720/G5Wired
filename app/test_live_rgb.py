"""One explicit G5 blue/restore cycle. Importing this module performs no I/O on USB."""
import argparse
from dataclasses import replace
import time

import driver
from test_parity import capture, SET


def plans():
    original = driver.Config(hz=1000, active=4, stages=(1200, 2000, 3200, 4800, 8000, 12800))
    blue = replace(original, dpi_colors=((0, 0, 255),)*6, led_colors=((0, 0, 255),)*7)
    restore = driver.reports(original)
    trial = driver.reports(blue)
    reference = tuple(p[36:] for n, p in capture().items()
                      if 47449 <= n <= 50611 and p[28:36] == SET)
    if len(reference) != 753 or reference != restore or len(trial) != 753:
        raise ValueError("Burst 3 parity failed")
    expected = dict(enumerate(bytes.fromhex("FF FF 00")*6, 0x20))
    expected.update({0x3E: 0xFF, 0x3F: 0})
    for old, new in zip(restore, trial, strict=True):
        address = int.from_bytes(old[4:6], "little") + old[3]
        if old[2] == 3 and address in expected:
            old = old[:6] + bytes([expected.pop(address)]) + old[7:]
        if old != new:
            raise ValueError("Unexpected change outside blue color fields")
    if expected:
        raise ValueError("Missing color fields")
    return blue, original


class Session:
    def __init__(self, device):
        self.device = device
        self.attempted = 0

    def get_feature_report(self, report, length):
        reply = bytes(self.device.get_feature_report(report, length))
        print("Feature 07 GET:", reply.hex(" ").upper(), flush=True)
        return reply

    def send_feature_report(self, frame):
        self.attempted += 1
        return self.device.send_feature_report(frame)


def cycle(device, configs, wait=time.sleep):
    blue, original = configs
    session = Session(device)
    try:
        driver._transfer(session, blue)
        print("Blue sent (753/753). Waiting 3 seconds.", flush=True)
        wait(3)
    finally:
        if session.attempted:
            print("Restoring Burst 3", flush=True)
            driver._transfer(session, original)
            print("Burst 3 sent (753/753).", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", required=True)
    parser.parse_args()
    configs = plans()
    device = driver._open_g5()
    try:
        cycle(device, configs)
    finally:
        device.close()
