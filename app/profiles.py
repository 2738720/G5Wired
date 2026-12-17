"""Local profile storage. Persist only named settings, never raw USB data."""
from dataclasses import asdict, replace
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import driver

from storage import data_dir

PROFILE = data_dir() / "user_profile.json"


def load(path=PROFILE):
    if not path.exists():
        # Last visually confirmed restore, distinct from the first captured image.
        return driver.Config(active=4, hz=1000, stages=(1200, 2000, 3200, 4800, 8000, 12800))
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.keys() != asdict(driver.Config()).keys():
        raise ValueError("Incomplete profile")
    for key in ("buttons", "stages", "dpi_colors", "led_colors"):
        if not isinstance(data[key], list):
            raise ValueError("Invalid slot list")
        data[key] = tuple(tuple(v) if isinstance(v, list) else v for v in data[key])
    config = driver.Config(**data)
    driver.segments(config)
    return config


def save(config, path=PROFILE):
    driver.segments(config)
    with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as stream:
        temp = Path(stream.name)
        json.dump(asdict(config), stream, indent=2)
        stream.write("\n")
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def palette(config, *, preview=False):
    """Use representative 8-bit colors for slots with only captured nibbles."""
    data = dict(driver.segments(config if preview else replace(config, brightness=7)))[0x20]
    def decode(values):
        return tuple((15 - n) * 17 for n in values)
    dpi = [(not preview and rgb) or decode(v & 15 for v in data[i*3:i*3+3])
           for i, rgb in enumerate(config.dpi_colors)]
    led = [(not preview and rgb) or decode(v >> 4 for v in data[i*3:i*3+3])
           for i, rgb in enumerate(config.led_colors[:6])]
    led.append((not preview and config.led_colors[6]) or decode((data[30] >> 4, data[30] & 15, data[31] & 15)))
    return dpi, led
