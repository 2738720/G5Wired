"""Validation and atomic storage for the local software macro library."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from storage import data_dir

LIBRARY = data_dir() / "macros.json"
MODES = ("Press once", "Hold to repeat", "Toggle")
REPEAT_GAP_MS = 50
TRIGGERS = {"Unbound": "", "Keyboard hotkey": None, "XButton1 / Back": "x1",
            "XButton2 / Forward": "x2", "Middle Click": "middle"}
SWIPES = {f"Middle swipe {d}": f"swipe:{d}" for d in ("up", "down", "left", "right")}
TRIGGERS.update(SWIPES)


def swipe(start, end):
    dx, dy = end[0] - start[0], end[1] - start[1]
    if max(abs(dx), abs(dy)) < 80:
        return None
    if abs(dx) >= 1.5 * abs(dy):
        return "right" if dx > 0 else "left"
    if abs(dy) >= 1.5 * abs(dx):
        return "down" if dy > 0 else "up"
    return None


MOUSE_BUTTONS = ("left", "right", "middle", "x1", "x2")
STEP_TYPES = {"Key press": "press", "Key release": "release", "Key combo": "combo",
              "Mouse click": "click", "Hold left (ms)": "hold_left", "Delay (ms)": "delay"}
MODIFIERS = ("ctrl", "alt", "shift", "win")
SPECIAL_KEYS = {
    "backspace": 0x08, "tab": 0x09, "enter": 0x0D, "pause": 0x13, "capslock": 0x14,
    "esc": 0x1B, "space": 0x20, "pageup": 0x21, "pagedown": 0x22, "end": 0x23,
    "home": 0x24, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "printscreen": 0x2C, "insert": 0x2D, "delete": 0x2E, "win": 0x5B,
    "menu": 0x5D, "numlock": 0x90, "scrolllock": 0x91, "shift": 0xA0,
    "ctrl": 0xA2, "alt": 0xA4, "volume_mute": 0xAD, "volume_down": 0xAE,
    "volume_up": 0xAF, "media_next": 0xB0, "media_previous": 0xB1, "media_stop": 0xB2,
    "media_play_pause": 0xB3, "semicolon": 0xBA, "equals": 0xBB, "comma": 0xBC,
    "minus": 0xBD, "period": 0xBE, "slash": 0xBF, "backtick": 0xC0,
    "leftbracket": 0xDB, "backslash": 0xDC, "rightbracket": 0xDD, "apostrophe": 0xDE,
}
KEY_CODES = {**SPECIAL_KEYS, **{key.lower(): ord(key) for key in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"},
             **{f"f{i}": 0x6F + i for i in range(1, 25)},
             **{f"num{i}": 0x60 + i for i in range(10)}}
ALIASES = {"control": "ctrl", "windows": "win", "escape": "esc", "return": "enter"}


def key_name(value):
    value = value.strip().lower() if isinstance(value, str) else ""
    value = ALIASES.get(value, value)
    if value not in KEY_CODES:
        raise ValueError(f"Unknown key {value!r}. Try A, Ctrl, Left, F8, or media_play_pause.")
    return value


def chord(value, *, hotkey=False):
    keys = tuple(key_name(part) for part in value.split("+")) if isinstance(value, str) else ()
    if not keys or len(set(keys)) != len(keys):
        raise ValueError("Enter distinct keys joined by +, such as Ctrl+Shift+F8.")
    if hotkey:
        main = [key for key in keys if key not in MODIFIERS]
        if len(main) != 1:
            raise ValueError("A hotkey needs one main key and optional Ctrl, Alt, Shift, or Win.")
        keys = tuple(key for key in MODIFIERS if key in keys) + tuple(main)
    return keys


def validate_step(step):
    if not isinstance(step, dict) or set(step) != {"action", "value"}:
        raise ValueError("Each step needs an action and a value.")
    action, value = step["action"], step["value"]
    if action == "hold_left":
        if type(value) is not int or not 1 <= value <= 600_000:
            raise ValueError("Left hold must be a whole number from 1 to 600000 ms.")
    elif action == "delay":
        if type(value) is not int or not 0 <= value <= 600_000:
            raise ValueError("Delay must be a whole number from 0 to 600000 ms.")
    elif action in ("press", "release"):
        value = key_name(value)
    elif action == "combo":
        value = "+".join(chord(value))
    elif action == "click":
        if value not in MOUSE_BUTTONS:
            raise ValueError("Choose Left, Right, Middle, X1, or X2 for a mouse click.")
    else:
        raise ValueError("Unknown step action.")
    return {"action": action, "value": value}


def validate_sequence(steps):
    if not isinstance(steps, list) or not 1 <= len(steps) <= 200:
        raise ValueError("A macro needs between 1 and 200 steps.")
    result, held = [], set()
    for i, raw in enumerate(steps, 1):
        try:
            step = validate_step(raw)
            action, value = step["action"], step["value"]
            if action == "press":
                if value in held:
                    raise ValueError(f"{value} is already held.")
                held.add(value)
            elif action == "release":
                if value not in held:
                    raise ValueError(f"{value} needs an earlier key press.")
                held.remove(value)
            result.append(step)
        except ValueError as error:
            raise ValueError(f"Step {i} — {error}") from error
    if held:
        raise ValueError("Add a release for " + ", ".join(sorted(held)) + ".")
    return result


def validate_library(items):
    if not isinstance(items, list):
        raise ValueError("The macro library must contain a list of macros.")
    result, names, triggers = [], set(), set()
    for item in items:
        if not isinstance(item, dict) or set(item) != {"name", "mode", "trigger", "steps"}:
            raise ValueError("Each macro needs a name, mode, trigger, and steps.")
        name = item["name"].strip() if isinstance(item["name"], str) else ""
        if not name or len(name) > 80 or any(ord(char) < 32 for char in name):
            raise ValueError("Enter a macro name with 1–80 characters on one line.")
        if name.casefold() in names:
            raise ValueError(f"A macro named {name!r} already exists.")
        names.add(name.casefold())
        mode, trigger = item["mode"], item["trigger"]
        if mode not in MODES:
            raise ValueError(f"{name} uses an unknown trigger mode.")
        if isinstance(trigger, str) and trigger.startswith("keyboard:"):
            trigger = "keyboard:" + "+".join(chord(trigger.removeprefix("keyboard:"), hotkey=True))
        elif trigger in SWIPES.values():
            if mode != "Press once":
                raise ValueError("Choose Press once for a swipe shortcut.")
        elif trigger not in ("", "x1", "x2", "middle"):
            raise ValueError(f"{name} uses an unknown trigger.")
        if trigger and trigger in triggers:
            raise ValueError("That trigger is already assigned to another macro.")
        triggers.add(trigger)
        if "middle" in triggers and triggers.intersection(SWIPES.values()):
            raise ValueError("Unbind Middle Click before adding swipes, or remove the swipe bindings first.")
        try:
            steps = validate_sequence(item["steps"])
        except ValueError as error:
            raise ValueError(f"{name} — {error}") from error
        result.append({"name": name, "mode": mode, "trigger": trigger, "steps": steps})
    return result


def starters():
    return [
        {"name": name, "mode": MODES[0], "trigger": "",
         "steps": [{"action": action, "value": value} for action, value in steps]}
        for name, steps in (
            ("Media Play/Pause", [("combo", "media_play_pause")]),
            ("Mute Mic (Windows supported apps)", [("combo", "win+alt+k")]),
            ("Window Snap Left", [("combo", "win+left")]),
            ("Window Snap Right", [("combo", "win+right")]),
            ("Copy/Paste helper", [("combo", "ctrl+c"), ("delay", 250), ("combo", "ctrl+v")]),
            ("Show Desktop", [("combo", "win+d")]),
        )
    ]


def load(path=None):
    path = LIBRARY if path is None else path
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return save(starters(), path)
    if not isinstance(data, dict) or set(data) != {"version", "macros"} or (
            type(data["version"]) is not int or data["version"] != 1):
        raise ValueError("Unsupported macros.json format.")
    return validate_library(data["macros"])


def save(items, path=None):
    path = LIBRARY if path is None else path
    items = validate_library(items)
    temp = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as stream:
            temp = Path(stream.name)
            json.dump({"version": 1, "macros": items}, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return items
