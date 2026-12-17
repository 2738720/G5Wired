"""Offline-first EWEADN G5 Wired configuration. All slot indices are zero-based."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
from time import sleep, perf_counter_ns

import sys

ROOT = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
VID, PID = 0x30FA, 0x1140
ALT_PID = 0x1D01
BURST_SLOT = 4
# Verified on USB 1D01 hardware: UI order (L, M, R, Back, Forward, DPI-, Extra, DPI+, Fire)
# maps Side Back -> slot 6 (0x000E) and Side Forward -> slot 7 (0x000F).
ALT_BUTTON_SLOTS = (0, 1, 2, 6, 7, 5, 3, 4, 8)
# DeviceFeature.ini [Chip], decimal. Code 11 is absent.
DPI = {
    200: 1, 400: 2, 600: 3, 800: 4, 1000: 5, 1200: 6, 1400: 7,
    1600: 8, 1800: 9, 2000: 10, 2400: 12, 3200: 13, 4000: 14,
    4800: 15, 5600: 16, 6400: 17, 7200: 18, 8000: 19, 8800: 20,
    9600: 21, 10400: 22, 11200: 23, 12800: 24,
}
RATES = {125: 7, 250: 3, 500: 1, 1000: 0}
MODES = {"DPI Breathing": 0x80, "Cycle Breathing": 0x90, "Constant": 0xA0,
         "Neon": 0xE0, "Ambilight": 0xF0, "Response": 0x98, "LED Off": None}


def _template():
    source = json.loads((ROOT / "baseline_config.json").read_bytes())
    image = source["first_apply_host_write_image"]
    blocks = []
    for row in image["segments"]:
        data = bytes.fromhex(row["bytes_hex"])
        if len(data) != row["length"]:
            raise ValueError("Incorrect segment length")
        blocks.append((int(row["start_address"], 16), data))
    # Pin the ordered bases, lengths and payloads independently of JSON formatting.
    raw = b"".join(pack("<HB", base, len(data)) + data for base, data in blocks)
    if (len(blocks) != 27 or image["byte_count"] != 697
            or sum(len(data) for _, data in blocks) != 697
            or sha256(raw).hexdigest() !=
            "f7010568721a34851d857200ae3a1dad77f64a5632c22e7323f53858924ac3e1"):
        raise ValueError("Unrecognized G5 sparse template")
    return tuple(blocks)


_TEMPLATE = _template()


@dataclass(frozen=True)
class Config:
    stages: tuple[int, ...] = (1200, 2000, 3200, 4800, 7200, 12800)
    active: int = 0
    enabled: int = 0x3F
    hz: int = 500
    mode: str = "Constant"
    speed: int = 4
    brightness: int = 7
    # None retains captured bytes, including the special packed action 0x3F.
    buttons: tuple[int | None, ...] = (None,) * 9
    dpi_colors: tuple[tuple[int, int, int] | None, ...] = (None,) * 6
    led_colors: tuple[tuple[int, int, int] | None, ...] = (None,) * 7


def _check(value, choices):
    if type(value) is not int or value not in choices:
        raise ValueError(f"Unsupported setting {value!r}")


def segments(config: Config):
    """Build a fresh sparse preview. Only named fields can be edited."""
    for slots, count in ((config.stages, 6), (config.buttons, 9),
                         (config.dpi_colors, 6), (config.led_colors, 7)):
        if type(slots) is not tuple or len(slots) != count:
            raise ValueError(f"Expected {count} slots")
    _check(config.active, range(6))
    _check(config.enabled, range(1, 64))
    if not config.enabled & (1 << config.active):
        raise ValueError("Active stage must be enabled")
    _check(config.hz, RATES)
    _check(config.speed, range(1, 7))
    _check(config.brightness, range(1, 8))
    if config.mode not in MODES:
        raise ValueError("Unsupported lighting mode")

    image = {base + i: b for base, data in _TEMPLATE for i, b in enumerate(data)}

    def field(address, mask, value):
        image[address] = (image[address] & ~mask) | (value & mask)

    for i, action in enumerate(config.buttons):
        if action is not None:
            _check(action, range(29))
            field(8 + i, 0x1F, action)
    for i, dpi in enumerate(config.stages):
        _check(dpi, DPI)
        code = DPI[dpi]
        field(0x13, 1 << i, (code >> 4) << i)
        shift = 4 if i % 2 == 0 else 0
        field(0x15 + i // 2, 15 << shift, code << shift)
    field(0x18, 7, config.active)
    field(0x19, 63, config.enabled)
    field(0x1E, 0xFF, RATES[config.hz])

    selector = MODES[config.mode]
    if selector is None:
        field(0x1C, 15, 7)  # Retain the template selector.
    else:
        field(0x1C, 0x7F, selector | (config.speed - 1))
    field(0x3F, 0x70, (7 - config.brightness) << 4)
    for bank, colors in enumerate((config.dpi_colors, config.led_colors)):
        for i, rgb in enumerate(colors):
            if rgb is None and config.brightness == 7:
                continue
            if rgb is not None and (type(rgb) is not tuple or len(rgb) != 3):
                raise ValueError("Expected RGB triple")
            for j in range(3):
                if i == 6:
                    address, shift = ((0x3E, 4), (0x3E, 0), (0x3F, 0))[j]
                else:
                    address, shift = 0x20 + 3*i + j, 4 * bank
                if rgb is None:
                    captured = (image[address] >> shift) & 15
                    component = (15 - captured) * 17
                else:
                    component = rgb[j]
                    _check(component, range(256))
                # Scale by brightness / 7 before quantizing, using exact integer arithmetic.
                nibble = (255 * 7 - component * config.brightness) // (16 * 7)
                field(address, 15 << shift, nibble << shift)
    return tuple((base, bytes(image[base+i] for i in range(len(data))))
                 for base, data in _TEMPLATE)


def reports(config: Config):
    return _frames(segments(config))


def _frames(blocks):
    frames = []
    for base, data in blocks:
        last = len(data) - 1
        for index, value in enumerate(data):
            frames.append(pack("<BBBBHBB", 7, 0x18, 3, index, base, value, last))
        frames.append(pack("<BBBBHBB", 7, 0x18, 9, 0, base, 0, last))
        frames.append(pack("<BBBBHBB", 7, 0x18, 0, 0, base, 0, 0))
    frames.extend((bytes.fromhex("07 18 10 00 00 00 00 00"),
                   bytes.fromhex("07 18 00 00 00 00 00 00")))
    return tuple(frames)


# Burst 3 last-data to finish intervals, in template order, microseconds.
_FINISH_US = (10517, 11884, 11093, 11490, 11694, 15831, 15180, 12017, 11227,
              11212, 11582, 10867, 11742, 11853, 10854, 12123, 11869, 11962,
              12144, 11969, 11963, 11531, 11621, 12019, 13975, 14188, 15574)


def _gaps(frames):
    finishes = iter(_FINISH_US)
    typical = {(3, 3): 123, (9, 0): 15837, (0, 3): 210, (0, 16): 191, (16, 0): 16000}
    return tuple(next(finishes) if b[2] == 9 else typical[a[2], b[2]]
                 for a, b in zip(frames, frames[1:]))


def _wait_until(deadline):
    remaining = deadline - perf_counter_ns()
    if remaining > 1_000_000:
        sleep((remaining - 500_000) / 1e9)
    while perf_counter_ns() < deadline:
        pass


def _send_paced(device, frames, gaps, delay=None):
    if len(frames) != 753 or len(gaps) != 752 or any(len(f) != 8 for f in frames):
        raise ValueError("Invalid G5 burst dimensions")
    starts, ends = [], []
    for i, frame in enumerate(frames):
        if i:
            # Keep the requested 16 ms minimum sleep after the global control.
            if i == len(frames)-1:
                (delay or sleep)(0.016)
            elif delay is None:
                _wait_until(starts[-1] + gaps[i-1]*1000)
            else:
                delay(gaps[i-1]/1e6)
        starts.append(perf_counter_ns())
        if device.send_feature_report(frame) != 8:
            raise OSError(f"Short SET_REPORT at index {i}")
        ends.append(perf_counter_ns())
    return starts, ends


def _transfer(device, config: Config, delay=None):
    """hidapi contract, also exercised with an in-memory recorder."""
    frames = reports(config)
    gaps = _gaps(frames)
    reply = bytes(device.get_feature_report(7, 16))
    if len(reply) != 16 or reply[0] != 7:
        raise OSError("Invalid Feature 07 reply")
    return _send_paced(device, frames, gaps, delay)


def apply(config: Config):
    """Apply a validated snapshot on the caller's worker thread."""
    segments(config)
    device = _open_g5()
    try:
        _transfer(device, config)
    finally:
        device.close()


class NoG5(OSError):
    """The normal G5 collection is absent."""


def probe():
    """Return the observed PID and stage without writing."""
    try:
        return PID, read_stage()
    except NoG5:
        device = _open_collection(ALT_PID)
        try:
            check_target_status(bytes(device.get_feature_report(7, 32)))
            return ALT_PID, None
        finally:
            device.close()


def burst_slot(pid=PID):
    if pid == PID:
        return BURST_SLOT
    if pid == ALT_PID:
        return ALT_BUTTON_SLOTS[BURST_SLOT]
    raise ValueError("Unsupported mouse")


def target_blocks(config, target):
    """Encode only the selected fields. No header, secondary banks or trailer."""
    image = {base+i: v for base, data in segments(config) for i, v in enumerate(data)}
    if type(target) is int and 0 <= target < 9:
        if target == 0 and config.buttons[0] not in (None, 1):
            raise ValueError("Keep the primary left click assigned on USB 1D01.")
        hw_slot = ALT_BUTTON_SLOTS[target]
        action = config.buttons[target]
        value = ((4 if target == 3 else 5) if action is None else action) if target in (3, 4) else image[8 + target]
        ranges = [(8 + hw_slot, bytes((value,)))]
    elif target == "SideButtons":
        ranges = [(0x000E, bytes((0x04, 0x05)))]
    elif target == "DPI":
        ranges = [(0x13, None), (0x15, 5)]
    elif target == "Polling":
        ranges = [(0x1e, None)]
    elif target == "Lighting":
        # DevDock 472EBD..472F00 packs seven palette enables into bits
        # 0..6 of 1D (46D652..46D683). Keep the captured high bit.
        # Sending the colors alone leaves the previous loop mask active.
        mode_len = 2 if config.mode == "Cycle Breathing" else 1
        if mode_len == 2:
            image[0x1d] |= 0x7f
        ranges = [(0x1c, mode_len), (0x20, 18), (0x3e, 2)]
    else:
        raise ValueError("Choose a single button or settings group.")
    blocks = []
    for addr, size in ranges:
        if isinstance(size, (bytes, bytearray)):
            blocks.append((addr, bytes(size)))
        else:
            count = 1 if size is None else size
            blocks.append((addr, bytes(image[i] for i in range(addr, addr + count))))
    return tuple(blocks)


def check_target_status(status):
    # Byte 1 is runtime state (00 and 25 observed on the same mouse).
    # Byte 9 cycles through 0..6 even without DPI edits on this 1D01.
    # The firmware word and trailing device marker are stable.
    if (len(status) != 32 or status[0] != 7 or status[2:4] != bytes.fromhex("60 09")
            or status[9] > 6 or status[15:19] != bytes.fromhex("08 20 5a a5")):
        raise OSError("Unexpected USB 1D01 status. No data sent.")


def apply_target(config, target):
    """Experimental 1D01 operation. Never fall back to a full profile."""
    _apply_scoped(ALT_PID, target_blocks(config, target))


def repair_sides(pid=ALT_PID):
    if pid == ALT_PID:
        _apply_scoped(ALT_PID, ((0x000E, bytes((0x04, 0x05))),))
    elif pid == PID:
        _apply_scoped(PID, ((0x000B, bytes((0x04, 0x05))),))
    else:
        raise ValueError("Unsupported mouse")


def _encode_shot_events(times, holds, end_wait_ms, events):
    if holds is None:
        holds = (20,) * len(times)
    if (not 1 <= len(times) <= 6 or times[0] != 0
            or len(holds) != len(times)
            or any(type(t) is not int or not 0 <= t <= 10000 for t in times)
            or any(type(h) is not int or not 1 <= h <= 127 for h in holds)
            or any(b - a <= h for (a, b), h in zip(zip(times, times[1:]), holds))
            or type(end_wait_ms) is not int or not holds[-1] < end_wait_ms <= 10000):
        raise ValueError("Invalid burst timing")

    # DevDock 470CF5: repeat count. At 47121A the delay high bit
    # marks a press. Left-button usage F1 has a separate up event
    # encoded as F1 with that bit clear in the vendor CustomMac data.
    for index, (time, hold) in enumerate(zip(times, holds)):
        gap = times[index + 1] - time - hold if index + 1 < len(times) else end_wait_ms - hold
        events.extend((0x80 | hold, 0xF1, (gap - 1) % 127 + 1, 0xF1))
        events.extend(bytes((127, 0)) * ((gap - 1) // 127))


def _pack_burst_blocks(events, pid, *, hold_repeat=False):
    # DevDock 43E61C / 46FAF7 / 474113: rptType 2 (CycleUntilRelease) sets
    # record[1] bit 7, record[6]=0x04 and button binding 0x0E; press-once uses 0x0D.
    # Publish the binding only after sending data and record.
    slot = burst_slot(pid)
    data = bytes((1, 0)) + events
    if len(data) > 1024:
        raise ValueError("Burst macro exceeds onboard storage")
    count = len(events) // 2
    rec1 = (0x80 if hold_repeat else 0) | (count & 0x7F)
    record = bytes((0, rec1, 0, 0, 0, 0, 0x04, (count >> 7) & 0x3F, 0, 0))
    address = 0xA0 + 10 * slot
    action = 0x0E if hold_repeat else 0x0D
    return (
        *((0x400 + i, data[i:i + 32]) for i in range(0, len(data), 32)),
        (address, record),
        (8 + slot, bytes((action,))),
    )


def burst_blocks(times, holds=None, pid=PID):
    """Build a press-once left-button macro in the Side Forward slot."""
    events = bytearray()
    last_hold = 20 if holds is None else (holds[-1] if holds else 20)
    end_wait = last_hold + 1 if type(last_hold) is int else 21
    _encode_shot_events(times, holds, end_wait, events)
    return _pack_burst_blocks(events, pid, hold_repeat=False)


def burst_cycles_blocks(cycles, pid=PID, hold_repeat=True):
    """Build a multi-cycle left-button burst macro with inter-burst recovery waits."""
    if not 1 <= len(cycles) <= 6:
        raise ValueError("Expected 1 to 6 burst cycles")
    events = bytearray()
    for times, holds, reset_ms in cycles:
        _encode_shot_events(times, holds, reset_ms, events)
    return _pack_burst_blocks(events, pid, hold_repeat=hold_repeat)


def apply_burst(pid, times=None, holds=None, *, cycles=None, hold_repeat=False):
    blocks = (burst_cycles_blocks(cycles, pid=pid, hold_repeat=hold_repeat)
              if cycles is not None else burst_blocks(times, holds, pid=pid))
    _apply_scoped(pid, blocks)


def restore_forward(pid):
    _apply_scoped(pid, ((8 + burst_slot(pid), bytes((0x05,))),))


def _apply_scoped(pid, blocks):
    if pid not in (PID, ALT_PID):
        raise ValueError("Unsupported mouse")
    frames = _frames(blocks)
    device = _open_collection(pid)
    try:
        status = bytes(device.get_feature_report(7, 32 if pid == ALT_PID else 16))
        if pid == ALT_PID:
            check_target_status(status)
        elif len(status) != 16 or status[0] != 7 or status[9] > 5:
            raise OSError("Unexpected USB 1140 status. No data sent.")
        for i, frame in enumerate(frames):
            if device.send_feature_report(frame) != 8:
                raise OSError(f"Transfer stopped at report {i+1}. Settings may be incomplete.")
            if i+1 < len(frames):
                pair = frame[2], frames[i+1][2]
                sleep({(3, 3): .000123, (3, 9): .012, (9, 0): .016,
                       (0, 3): .00025, (0, 16): .00025, (16, 0): .016}[pair])
        sleep(.35)
        check = bytes(device.get_feature_report(7, 16))
        if (len(check) != 16 or check[0] != 7 or check[2:4] != status[2:4]
                or check[9] > (6 if pid == ALT_PID else 5)):
            raise OSError("Data sent, but the mouse did not return a valid status.")
    finally:
        device.close()


def read_stage():
    """Read only the active index. The rest of the image is not readable here."""
    return _read_and_close(_open_g5())


def _read_and_close(device):
    try:
        reply = bytes(device.get_feature_report(7, 16))
        if len(reply) != 16 or reply[0] != 7 or reply[9] > 5:
            raise OSError("Invalid G5 stage reply")
        return reply[9]
    finally:
        device.close()



def _open_g5(*, show_path=False):
    return _open_collection(PID, show_path=show_path)


def _open_collection(pid, *, show_path=False, page=0xFF01):
    """Deferred hidapi binding. No enumeration on import or during dry runs."""
    import hid

    matches = [row for row in hid.enumerate(VID, pid)
               if (row["vendor_id"], row["product_id"], row["interface_number"],
                   row["usage_page"], row["usage"]) == (VID, pid, 1, page, 1)]
    if pid == ALT_PID:
        matches = [row for row in matches if row.get("manufacturer_string") == "INSTANT"
                   and (row.get("product_string") or "").strip() == "USB GAMING MOUSE"
                   and row.get("release_number") == 0x0100]
    if not matches:
        raise NoG5("Mouse collection missing")
    if len(matches) != 1:
        raise OSError("Expected exactly one G5 Wired Feature collection")
    device = hid.device()
    device.open_path(matches[0]["path"])
    if show_path:
        print("Opened", matches[0]["path"].decode(), flush=True)
    return device
