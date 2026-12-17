"""Only replay the pinned USBPcap SET payloads for bursts 1 and 3."""
import argparse
import time
import capture_timing
import driver


def plans():
    one, _, three = capture_timing.bursts()
    configs = (driver.Config(), driver.Config(active=4, hz=1000,
               stages=(1200, 2000, 3200, 4800, 8000, 12800)))
    result = []
    for (frames, starts, ends), config in zip((one, three), configs, strict=True):
        if frames != driver.reports(config) or len(frames) != 753:
            raise ValueError("Capture differs from approved template")
        gaps = tuple(b-a for a, b in zip(starts, starts[1:]))
        result.append((frames, gaps))
    return result


def get(device, label):
    reply = bytes(device.get_feature_report(7, 16))
    print(label, reply.hex(" ").upper(), flush=True)
    if len(reply) != 16 or reply[0] != 7:
        raise OSError("Invalid Feature 07 reply")


def run(device, one, three, wait=time.sleep, delay=None):
    get(device, "Initial GET")
    try:
        first = driver._send_paced(device, *one, delay=delay)
        wait(3)
        get(device, "After Burst 1")
    finally:
        last = driver._send_paced(device, *three, delay=delay)
        wait(1)
        get(device, "After Burst 3")
    for number, plan, (starts, ends) in ((1, one, first), (3, three, last)):
        print(f"Burst {number} 753 SETs, host duration {(ends[-1]-starts[0])/1e6:.3f} ms")
        capture_timing.stats(plan[0], [t//1000 for t in starts], [t//1000 for t in ends])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    one, three = plans()
    if args.live:
        mouse = driver._open_g5(show_path=True)
        try:
            run(mouse, one, three)
        finally:
            mouse.close()
    else:
        from test_parity import Recorder
        fake = Recorder(bytes([7])+bytes(15))
        waits = []
        run(fake, one, three, wait=fake.events.append, delay=waits.append)
        read = ("GET", 7, 16)
        if fake.events != [read, *one[0], 3, read, *three[0], 1, read]:
            raise ValueError("Incorrect replay order")
        print("Offline replay passed")
