"""No real listeners, input, HID, or games are used by these tests."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from arsenal import COLUMNS, GUNS
from main import App
from macro_runtime import Runtime
from valorant import beats, PracticeSettings


class PracticeTests(unittest.TestCase):
    def test_shop(self):
        guns = [gun for col in COLUMNS for _, group in col for gun in group]
        self.assertEqual(len(guns), 20)
        self.assertCountEqual(guns, GUNS.keys())
        for gun in guns:
            _, rate, size = GUNS[gun]
            for count in range(1, 7):
                times = beats(gun, count)
                self.assertEqual(len(times), min(count, size))
                self.assertEqual(times[0], 0)
                for i, value in enumerate(times):
                    self.assertLessEqual(abs(value-i*1000/rate), .5)
        self.assertEqual(beats("Warden",3), [0,143,286])
        self.assertEqual(beats("Vandal",3), [0,103,205])

    def test_remember_and_recover(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"practice.json"
            settings = PracticeSettings(path)
            self.assertTrue(settings.auto_write)
            settings.weapon, settings.count, settings.key, settings.auto_write = "Operator", 4, "F9", False
            settings.save()
            self.assertEqual(vars(PracticeSettings(path)),vars(settings))
            path.write_text('{"weapon":"Phantom","key":"F6","count":2}')
            loaded = PracticeSettings(path)
            self.assertEqual((loaded.weapon, loaded.key, loaded.count, loaded.auto_write), ("Phantom", "F6", 2, True))
            path.write_text('{"weapon":"Phantom","key":"F6","count":2,"auto_write":"yes"}')
            self.assertTrue(PracticeSettings(path).auto_write)
            for data in ("{", "null", '{"weapon":[]}', '{"weapon":"Bad"}'):
                path.write_text(data)
                recovered = PracticeSettings(path)
                self.assertEqual((recovered.weapon, recovered.auto_write), ("Vandal", True))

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
