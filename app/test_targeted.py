"""Offline regression tests. No physical device or global input hooks."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch, Mock

import driver
import macros
import profiles
from side_buttons import SideButtons
from macro_runtime import Runtime
from studio import gradient

STATUS = bytes.fromhex("07 00 60 09 19 00 03 2f 21 01 00 dc 02 00 00 08 20 5a a5") + bytes(13)


class Targeted(TestCase):
    def test_side_reports(self):
        runtime = Runtime()
        runtime.backend = Mock()
        sides = SideButtons(runtime)
        for report in ("06f805", "06f805", "06f885", "06f705", "06f785", "06f605", "07f805", "06f807", "06"):
            sides.receive(bytes.fromhex(report))
        self.assertEqual([v.args for v in runtime.backend.mouse_button.call_args_list],
                         [("x2", True), ("x2", False), ("x1", True), ("x1", False)])
        self.assertTrue(runtime.events.empty())
        runtime.session = object()
        runtime.set_library([dict(macros.starters()[0], trigger="x2")])
        runtime.start = Mock()
        sides.receive(bytes.fromhex("06f805"))
        sides.release()
        list(runtime.poll())
        runtime.start.assert_called_once()
        self.assertFalse(runtime.buttons or sides.held)

    def test_live_state_and_stable_fields(self):
        live = bytes.fromhex("07 25 60 09 19 00 03 df 17 03 00 87 09 00 00 08 20 5a a5") + bytes(13)
        driver.check_target_status(live)
        with patch.object(driver, "_open_g5", side_effect=driver.NoG5()), patch.object(driver, "_open_collection") as op:
            for index in range(7):
                report = bytearray(live)
                report[9] = index
                op.return_value.get_feature_report.return_value = report
                self.assertEqual(driver.probe(), (driver.ALT_PID, None))
        for index in (0, 2, 3, 9, 15, 16, 17, 18):
            changed = bytearray(live)
            changed[index] ^= 0xff
            with self.assertRaises(OSError):
                driver.check_target_status(changed)
        with self.assertRaises(OSError):
            driver.check_target_status(live[:16])

    def test_forward_practice(self):
        runtime = Runtime()
        runtime.set_library([dict(macros.starters()[0], trigger="x2")])
        runtime.start = Mock()
        for practice in (True, False):
            runtime.practice = practice
            runtime.start.assert_not_called()
            runtime.handle("mouse", "x2", True, None)
            runtime.handle("mouse", "x2", False, None)
        runtime.start.assert_called_once()

    def test_fire(self):
        cfg = replace(driver.Config(), buttons=(None,) * 8 + (2,))
        with patch.object(driver, "_open_collection") as op, patch.object(driver, "sleep"):
            device = op.return_value
            device.get_feature_report.side_effect = [STATUS, STATUS[:16]]
            device.send_feature_report.return_value = 8
            driver.apply_target(cfg, 8)
            op.assert_called_once_with(0x1d01)
            device.close.assert_called_once()
            self.assertEqual([call.args[0].hex() for call in device.send_feature_report.call_args_list],
                ["0718030010000200", "0718090010000000", "0718000010000000",
                 "0718100000000000", "0718000000000000"])

    def test_scope(self):
        cfg = driver.Config()
        expected = {i: {8+i} for i in range(9)}
        expected.update(DPI={19,21,22,23,24,25}, Polling={30}, Lighting={*range(32,50),28,62,63})
        for target, addresses in expected.items():
            blocks = driver.target_blocks(cfg, target)
            self.assertEqual({a+i for a, b in blocks for i in range(len(b))}, addresses)
            self.assertTrue(all(a//32 == (a+len(b)-1)//32 for a, b in blocks))
            self.assertTrue(all(len(f) == 8 for f in driver._frames(blocks)))
        for bad in (-1,9,True,"all",None):
            with self.assertRaises(ValueError):
                driver.target_blocks(cfg, bad)
        with self.assertRaises(ValueError):
            driver.target_blocks(replace(cfg, buttons=(0,) + (None,)*8), 0)

    def test_reject_unknown_and_short_write(self):
        with patch.object(driver, "_open_collection") as op:
            device = op.return_value
            device.get_feature_report.return_value = bytes(32)
            with self.assertRaises(OSError):
                driver.apply_target(driver.Config(), 8)
            device.send_feature_report.assert_not_called()
            device.get_feature_report.return_value = STATUS
            device.send_feature_report.return_value = 7
            with self.assertRaises(OSError):
                driver.apply_target(driver.Config(), "Lighting")
            device.send_feature_report.assert_called_once()

    def test_all_groups(self):
        for target in [*range(9), "DPI", "Polling", "Lighting"]:
            with patch.object(driver, "_open_collection") as op, patch.object(driver, "sleep"):
                device = op.return_value
                device.get_feature_report.side_effect = [STATUS, STATUS[:16]]
                device.send_feature_report.return_value = 8
                driver.apply_target(driver.Config(active=1), target)
                self.assertEqual(device.send_feature_report.call_count,
                                 len(driver._frames(driver.target_blocks(driver.Config(), target))))

    def test_macro_storage_boundaries(self):
        config = driver.Config()
        captured = dict(driver.segments(config))[0x400]
        self.assertEqual(len(captured), 10)
        for target in (*range(9), "DPI", "Polling", "Lighting"):
            with self.subTest(target=target):
                blocks = driver.target_blocks(config, target)
                self.assertTrue(all(base + len(data) <= 0x400 for base, data in blocks))
                if type(target) is int:
                    self.assertEqual([(base, len(data)) for base, data in blocks], [(8+target, 1)])
        remapped = replace(config, buttons=(1,2,3,4,5,6,0,11,8))
        self.assertEqual(dict(driver.segments(remapped))[0x400], captured)

    def test_swipe(self):
        for point, expected in [((0,79),None),((80,80),None),((0,-80),"up"),
                                ((10,120),"down"),((-95,5),"left"),((81,2),"right")]:
            self.assertEqual(macros.swipe((0,0),point), expected)
        runtime = Runtime()
        item = dict(macros.starters()[0], trigger="swipe:left", mode="Press once")
        runtime.set_library(macros.validate_library([item]))
        runtime.start = Mock()
        for practice in (True, False):
            runtime.practice = practice
            runtime.handle("mouse","middle",True,(100,100))
            runtime.start.assert_not_called()
            runtime.handle("mouse","middle",False,(10,100))
        runtime.start.assert_called_once()
        with self.assertRaises(ValueError):
            macros.validate_library([item, dict(item, name="Second", trigger="middle")])
        with self.assertRaises(ValueError):
            macros.validate_library([dict(item, mode="Toggle")])

    def test_ember_has_seven_warm_steps(self):
        cfg = driver.Config(mode="Cycle Breathing", led_colors=gradient("Ember",7))
        colors = profiles.palette(cfg, preview=True)[1]
        self.assertTrue(all(r >= g and b == 0 for r,g,b in colors))
        self.assertEqual(len(set(colors)), 7)
        self.assertEqual(colors[-1], (255,238,0))

    def test_gradients(self):
        for name in ("Aurora", "Ember", "Lagoon", "Sunset"):
            cfg = driver.Config(mode="Cycle Breathing", dpi_colors=gradient(name,6), led_colors=gradient(name,7))
            self.assertEqual(len(driver.reports(cfg)),753)
            blocks = dict(driver.target_blocks(cfg, "Lighting"))
            self.assertEqual(blocks[0x1c], bytes([0x93, 0xff]))
            self.assertEqual(set(blocks), {0x1c, 0x20, 0x3e})
            colors = [tuple(b >> 4 for b in blocks[0x20][i:i+3]) for i in range(0,18,3)]
            a, b = blocks[0x3e]
            colors.append((a >> 4, a & 15, b & 15))
            self.assertEqual(colors, [tuple((255-c)//16 for c in rgb) for rgb in cfg.led_colors])
            self.assertEqual(len(set(colors)), 7)
            self.assertEqual(profiles.palette(cfg, preview=True)[1],
                             [tuple((15-c)*17 for c in color) for color in colors])
