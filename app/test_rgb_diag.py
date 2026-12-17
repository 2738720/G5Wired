"""G5 Constant mode color diagnostic. Default to a USB-free preflight."""
import argparse
from dataclasses import replace
import time

import driver
import test_live_rgb


def image(config):
    return {base+i: value for base, data in driver.segments(config)
            for i, value in enumerate(data)}


def preflight():
    previous, original = test_live_rgb.plans()  # Verifies restore against captured Burst 3.
    base = image(original)
    if (base[0x18], base[0x1C], base[0x2C], base[0x2D], base[0x2E]) != (
            0x1C, 0xA3, 0x00, 0xFF, 0xFF):
        raise ValueError("Unexpected Burst 3 selection or colors")
    print("test_live_rgb.py changes relative to Burst 3 (hex)", flush=True)
    for addr, value in image(previous).items():
        if value != base[addr]:
            print(f"0x{addr:04X}  {base[addr]:02X} -> {value:02X}")

    a = replace(original, dpi_colors=(None,)*4 + ((0, 0, 255), None))
    green = (0, 255, 0)
    b = replace(original, dpi_colors=(green,)*6, led_colors=(green,)*7)
    expected_a = {0x2C: 0x0F, 0x2D: 0xFF, 0x2E: 0xF0}
    expected_b = dict(enumerate(bytes.fromhex("FF 00 FF")*6, 0x20))
    expected_b.update({0x3E: 0xF0, 0x3F: 0x0F})
    for name, config, edits in (("A", a, expected_a), ("B", b, expected_b)):
        if image(config) != base | edits:
            raise ValueError(f"Unexpected phase {name} image")
        for old, new in zip(driver.reports(original), driver.reports(config), strict=True):
            addr = int.from_bytes(old[4:6], "little") + old[3]
            if old[2] == 3 and addr in edits:
                old = old[:6] + bytes([edits[addr]]) + old[7:]
            if old != new:
                raise ValueError(f"Unexpected phase {name} report")
        print(f"Phase {name} verified, 753 reports", flush=True)
    return a, b, original


def run(device, a, b, original, wait=time.sleep):
    session = test_live_rgb.Session(device)
    try:
        driver._transfer(session, a)
        print(">>> PHASE A: SHOULD BE BLUE <<<", flush=True)
        wait(4)
        driver._transfer(session, b)
        print(">>> PHASE B: SHOULD BE GREEN <<<", flush=True)
        wait(4)
    finally:
        if session.attempted:
            driver._transfer(session, original)
            print("Burst 3 restore sent (753/753)", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    plans = preflight()
    if args.live:
        mouse = driver._open_g5()
        try:
            run(mouse, *plans)
        finally:
            mouse.close()
