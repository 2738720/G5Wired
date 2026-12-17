"""Macro storage, validation and playback tests. Input stays inside the fake backend."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest

import macros
from valorant import WEAPONS, preset
from macro_runtime import Runtime


def step(action, value):
    return {"action": action, "value": value}


def macro(name, trigger="", mode="Press once", steps=None):
    return {"name": name, "trigger": trigger, "mode": mode,
            "steps": [step("combo", "Ctrl+C")] if steps is None else steps}


class Storage(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "macros.json"

    def test_first_load_creates_unbound_starters(self):
        expected = macros.starters()
        self.assertEqual(len(expected), 6)
        self.assertTrue(all(not item["trigger"] for item in expected))
        self.assertEqual(macros.load(self.path), expected)
        self.assertTrue(self.path.is_file())
        self.assertEqual(macros.load(self.path), expected)

    def test_round_trip_and_empty_library(self):
        item = macro("Résumé", "keyboard:Shift+Ctrl+F9", "Toggle", [
            step("press", "Control"), step("delay", 125), step("combo", "C"),
            step("release", "Ctrl"), step("click", "middle")])
        saved = macros.save([item], self.path)
        self.assertEqual(saved[0]["trigger"], "keyboard:ctrl+shift+f9")
        self.assertEqual(macros.load(self.path), saved)
        self.assertIn("Résumé", self.path.read_text(encoding="utf-8"))
        macros.save([], self.path)
        self.assertEqual(macros.load(self.path), [])

    def test_bad_file_is_preserved(self):
        for content in ("{broken", '{"version":true,"macros":[]}', '{"version":2,"macros":[]}'):
            with self.subTest(content=content):
                self.path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    macros.load(self.path)
                self.assertEqual(self.path.read_text(encoding="utf-8"), content)

    def test_invalid_save_leaves_previous_library(self):
        expected = macros.load(self.path)
        with self.assertRaises(ValueError):
            macros.save([macro("First", "x1"), macro("Second", "x1")], self.path)
        self.assertEqual(macros.load(self.path), expected)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


class Validation(unittest.TestCase):
    def test_burst_windows(self):
        for weapon, (_, ads, _, _) in WEAPONS.items():
            for sight in ("Hip fire", "ADS"):
                if sight == "ADS" and not ads:
                    with self.assertRaises(ValueError):
                        preset(weapon, sight, 3, None, "Hold to repeat", "x1")
                    continue
                for count in range(1, 7):
                    for mode in macros.MODES[:2]:
                        item, rate, hold, gap = preset(weapon, sight, count, None, mode, "x1")
                        macros.validate_library([item])
                        self.assertLess((count - 1) * 1000 / rate, hold)
                        self.assertLess(hold, count * 1000 / rate)
                        if mode == "Hold to repeat":
                            self.assertEqual(item["steps"][1]["value"] + macros.REPEAT_GAP_MS, gap)
                        else:
                            self.assertEqual(len(item["steps"]), 1)
        for value in (True, 0, -5, 600001, "5"):
            with self.assertRaises(ValueError):
                macros.validate_step(step("hold_left", value))

    def test_valid_step_shapes_and_held_combo(self):
        result = macros.validate_sequence([step("press", "Ctrl"), step("combo", "CTRL+v"),
                                           step("click", "x2"), step("delay", 0), step("release", "ctrl")])
        self.assertEqual(result[1], step("combo", "ctrl+v"))

    def test_invalid_sequences(self):
        for steps in (None, [], [None], [step("delay", True)], [step("delay", -1)],
                      [step("delay", 600_001)], [step("delay", 1.5)], [step("press", "a")],
                      [step("release", "a")], [step("press", "a"), step("press", "a")],
                      [step("combo", "ctrl+ctrl")], [step("combo", "ctrl+")],
                      [step("click", "unknown")], [step("unknown", 0)], [step("delay", 1)] * 201):
            with self.subTest(steps=steps), self.assertRaises(ValueError):
                macros.validate_sequence(steps)

    def test_invalid_bindings_and_duplicate_names(self):
        for items in ([macro("Demo"), macro(" demo ")], [macro("", "x1")],
                      [macro("Demo", "left")], [macro("Demo", "keyboard:ctrl+alt")],
                      [macro("Demo", "keyboard:a+b")], [macro("Demo", "x1", "Repeat")],
                      [macro("One", "keyboard:Ctrl+Shift+F8"), macro("Two", "keyboard:shift+ctrl+f8")]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                macros.validate_library(items)


class FakeInput:
    def __init__(self):
        self.calls = []
        self.sent = Event()

    def key(self, name, pressed):
        self.calls.append((name, pressed))
        self.sent.set()

    mouse_button = key

    def already_down(self, key):
        return False


class Playback(unittest.TestCase):
    def test_side_release_interrupts_left_hold(self):
        item = macro("Burst", "x1", "Hold to repeat", [step("hold_left", 60000)])
        self.runtime.set_library([item])
        self.runtime.handle("mouse", "x1", True)
        self.assertTrue(self.input.sent.wait(1))
        self.runtime.handle("mouse", "x1", False)
        self.wait_for_completion()
        self.assertEqual(self.input.calls, [("left", True), ("left", False)])

    def setUp(self):
        self.input = FakeInput()
        self.runtime = Runtime(lambda: self.input)
        self.addCleanup(self.runtime.close)

    def wait_for_completion(self):
        worker = self.runtime.active["worker"]
        worker.join(timeout=1)
        self.assertFalse(worker.is_alive())

    def test_keyboard_tap_waits_for_modifiers_and_ignores_auto_repeat(self):
        self.runtime.set_library(macros.validate_library([macro("Copy", "keyboard:ctrl+f8")]))
        self.runtime.handle("key", 0xA3, True)  # Right Ctrl
        self.runtime.handle("key", macros.KEY_CODES["f8"], True)
        self.runtime.handle("key", macros.KEY_CODES["f8"], True)
        self.assertFalse(self.runtime.active["ready"].is_set())
        self.runtime.handle("key", 0xA3, False)
        self.wait_for_completion()
        self.assertEqual(self.input.calls, [("ctrl", True), ("c", True), ("c", False), ("ctrl", False)])

    def test_hold_release_and_second_toggle_press_cancel_during_delay(self):
        for mode in ("Hold to repeat", "Toggle"):
            with self.subTest(mode=mode):
                self.input.calls.clear()
                self.input.sent.clear()
                self.runtime.set_library([macro("Long hold", "x1", mode, [
                    step("press", "a"), step("delay", 60_000), step("release", "a")])])
                self.runtime.handle("mouse", "x1", True)
                self.assertTrue(self.input.sent.wait(1))
                self.runtime.handle("mouse", "x1", False)
                if mode == "Toggle":
                    self.assertFalse(self.runtime.active["cancel"].is_set())
                    self.runtime.handle("mouse", "x1", True)
                self.wait_for_completion()
                self.assertEqual(self.input.calls, [("a", True), ("a", False)])
                list(self.runtime.poll())
                self.runtime.handle("mouse", "x1", False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
