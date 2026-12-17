"""No real listeners, input, HID, or games are used by these tests."""
import random
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from arsenal import COLUMNS, DEFAULT_SHOTS, DISABLED_GUNS, GUNS, MAX_SHOTS, RECOVERY_MS
import driver
from main import App
from macro_runtime import Runtime
from valorant import (
    beats, burst_plan, jitter_cap, PracticeSettings,
    repeat_burst_plan, reset_jitter_cap, reset_wait_ms,
)


class PracticeTests(unittest.TestCase):
    def test_shop(self):
        guns = [gun for col in COLUMNS for _, group in col for gun in group]
        self.assertEqual(len(guns), 20)
        self.assertCountEqual(guns, GUNS.keys())
        self.assertEqual(set(MAX_SHOTS) | DISABLED_GUNS, set(GUNS))
        self.assertFalse(set(MAX_SHOTS) & DISABLED_GUNS)
        self.assertEqual(len(MAX_SHOTS), 12)
        self.assertEqual(len(DISABLED_GUNS), 8)
        self.assertEqual(set(RECOVERY_MS), set(MAX_SHOTS))
        self.assertEqual(set(DEFAULT_SHOTS), set(MAX_SHOTS))
        for gun, limit in MAX_SHOTS.items():
            _, rate, size = GUNS[gun]
            self.assertTrue(1 <= DEFAULT_SHOTS[gun] <= limit)
            for count in range(1, limit + 1):
                times = beats(gun, count)
                self.assertEqual(len(times), min(count, size, limit))
                self.assertEqual(times[0], 0)
                for i, value in enumerate(times):
                    self.assertLessEqual(abs(value-i*1000/rate), .5)
        self.assertEqual(beats("Sheriff", 5), [0])
        self.assertEqual(beats("Bandit", 4), [0])
        self.assertEqual(len(beats("Vandal", 6)), 3)
        self.assertEqual(len(beats("Phantom", 6)), 4)
        self.assertEqual(beats("Warden", 3), [0, 143])
        self.assertEqual(beats("Vandal", 3), [0, 103, 205])
        for disabled in ("Operator", "Outlaw", "Odin", "Bucky", "Shorty"):
            with self.assertRaises(ValueError):
                beats(disabled, 1)

    def test_repeat_burst_and_recovery(self):
        rng = random.Random(6789)
        self.assertEqual(reset_wait_ms("Sheriff", 1), 770)
        self.assertEqual(reset_wait_ms("Bandit", 1), 420)
        self.assertEqual(reset_wait_ms("Vandal", 2), 395)
        self.assertEqual(reset_wait_ms("Vandal", 3), 395)
        self.assertEqual(reset_wait_ms("Phantom", 3), 370)
        self.assertEqual(reset_wait_ms("Phantom", 4), 390)
        self.assertEqual(reset_wait_ms("Guardian", 2), 410)
        self.assertEqual(reset_wait_ms("Warden", 2), 425)
        for gun, limit in MAX_SHOTS.items():
            _, rate, _ = GUNS[gun]
            for count in range(1, limit + 1):
                min_reset = reset_wait_ms(gun, count)
                self.assertGreaterEqual(min_reset, RECOVERY_MS[gun] + 20)
                self.assertGreater(min_reset, 1000 / rate)
                exact = repeat_burst_plan(gun, count, jitter=False)
                self.assertEqual(len(exact), 1)
                self.assertEqual(exact[0][2], min_reset)
                cycles = repeat_burst_plan(gun, count, jitter=True, rng=rng)
                cap = reset_jitter_cap(min_reset)
                self.assertEqual(len(cycles), 4 if min_reset >= 800 else 5)
                for _, _, r in cycles:
                    self.assertGreaterEqual(r, min_reset)
                    self.assertLessEqual(r, min_reset + cap)
                driver.burst_cycles_blocks(cycles, pid=driver.ALT_PID, hold_repeat=True)
        resets = {c[2] for c in repeat_burst_plan("Vandal", 2, jitter=True, rng=rng)}
        self.assertGreater(len(resets), 1)

    def test_burst_plan_jitter(self):
        rng = random.Random(12345)
        for gun, limit in MAX_SHOTS.items():
            _, rate, _ = GUNS[gun]
            cap = jitter_cap(rate)
            for count in range(1, limit + 1):
                base = beats(gun, count)
                self.assertEqual(burst_plan(gun, count, jitter=False), (tuple(base), (20,) * len(base)))
                times, holds = burst_plan(gun, count, jitter=True, rng=rng)
                self.assertEqual(len(times), len(base))
                self.assertEqual(len(holds), len(base))
                self.assertEqual(times[0], 0)
                self.assertTrue(all(18 <= h <= 24 for h in holds))
                for (ba, bb), (ta, tb) in zip(zip(base, base[1:]), zip(times, times[1:])):
                    self.assertGreaterEqual(tb - ta, bb - ba)
                    self.assertLessEqual(tb - ta, (bb - ba) + cap)
                driver.burst_blocks(times, holds)
        rolls = {burst_plan("Vandal", 2, jitter=True, rng=rng) for _ in range(12)}
        self.assertGreater(len(rolls), 1)

    def test_remember_and_recover(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"practice.json"
            settings = PracticeSettings(path)
            self.assertEqual((settings.weapon, settings.count), ("Vandal", 2))
            self.assertTrue(settings.auto_write)
            self.assertTrue(settings.jitter)
            self.assertTrue(settings.hold_repeat)
            settings.select_weapon("Phantom")
            settings.set_count(4)
            settings.select_weapon("Sheriff")
            self.assertEqual(settings.count, 1)
            settings.key = "F9"
            settings.auto_write, settings.jitter, settings.hold_repeat = False, False, False
            settings.save()
            loaded_saved = PracticeSettings(path)
            self.assertEqual(vars(loaded_saved), vars(settings))
            loaded_saved.select_weapon("Phantom")
            self.assertEqual(loaded_saved.count, 4)
            path.write_text('{"weapon":"Phantom","key":"F6","count":2}')
            loaded = PracticeSettings(path)
            self.assertEqual((loaded.weapon, loaded.key, loaded.count, loaded.auto_write, loaded.jitter, loaded.hold_repeat),
                             ("Phantom", "F6", 2, True, True, True))
            path.write_text('{"weapon":"Sheriff","key":"Space","count":3}')
            self.assertEqual(PracticeSettings(path).count, 1)
            path.write_text('{"weapon":"Operator","key":"F8","count":4,"auto_write":false}')
            migrated = PracticeSettings(path)
            self.assertEqual((migrated.weapon, migrated.key, migrated.count, migrated.auto_write),
                             ("Vandal", "F8", 2, False))
            path.write_text('{"weapon":"Phantom","key":"F6","count":2,"auto_write":"yes","jitter":1,"hold_repeat":"no"}')
            recovered_flags = PracticeSettings(path)
            self.assertTrue(recovered_flags.auto_write and recovered_flags.jitter and recovered_flags.hold_repeat)
            for data in ("{", "null", '{"weapon":[]}', '{"weapon":"Bad"}'):
                path.write_text(data)
                recovered = PracticeSettings(path)
                self.assertEqual((recovered.weapon, recovered.count, recovered.auto_write, recovered.jitter, recovered.hold_repeat),
                                 ("Vandal", 2, True, True, True))

    def setUp(self):
        backend = Mock()
        backend.down.return_value = False
        backend.listen.side_effect = lambda emit: (Mock(), Mock())
        runtime = self.runtime = Runtime(lambda: backend)
        self.addCleanup(runtime.close)
        self.app = Mock(game=None, exit_pending=False, macro_runtime=runtime)
        self.app.update_pause.side_effect = lambda: App.update_pause(self.app)
        self.app.tabs.get.return_value = "Buttons"

    def scan(self, value):
        with patch("main.game_running", side_effect=[value]):
            App.check_game(self.app)

    def test_launch_alt_tab_exit_and_relaunch(self):
        r = self.runtime
        item = {"name":"Example", "trigger":"x2", "mode":"Press once", "steps":[]}
        r.set_library([item])
        r.enable()
        old = r.session
        r.events.put((old, "mouse", "x2", True))
        listener = r.listeners[0]
        self.scan(True)
        listener.stop.assert_called_once()
        self.assertFalse(r.enabled)
        self.assertFalse(r.start(item, test=True))
        self.app.tabs.get.return_value = "Macros"
        self.scan(True)
        self.scan(False)
        self.assertFalse(r.enabled)
        self.scan(False)
        self.assertTrue(r.enabled)
        self.assertIsNot(r.session, old)
        self.assertEqual(r.bindings, {"x2":item})
        list(r.poll())
        self.assertFalse(r.buttons)
        self.scan(True)
        self.assertFalse(r.enabled)
        r.disable()
        self.scan(False)
        self.scan(False)
        self.assertFalse(r.enabled)

    def test_scan_failure_and_disabled_start(self):
        self.scan(True)
        self.scan(False)
        self.scan(False)
        self.assertFalse(self.runtime.enabled)
        self.runtime.enable()
        self.scan(OSError("unavailable"))
        self.assertFalse(self.runtime.enabled)
        self.scan(False)
        self.assertTrue(self.runtime.enabled)
