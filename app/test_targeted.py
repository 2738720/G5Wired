"""Offline regression tests. No physical device or global input hooks."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch, Mock

import arsenal
import driver
import macros
import profiles
from side_buttons import SideButtons
from macro_runtime import Runtime
from studio import gradient
from valorant import beats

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
        expected = {i: {8 + driver.ALT_BUTTON_SLOTS[i]} for i in range(9)}
        expected.update(SideButtons={0x0E, 0x0F}, DPI={19,21,22,23,24,25}, Polling={30}, Lighting={*range(32,50),28,62,63})
        for target, addresses in expected.items():
            blocks = driver.target_blocks(cfg, target)
            self.assertEqual({a+i for a, b in blocks for i in range(len(b))}, addresses)
            self.assertTrue(all(a//32 == (a+len(b)-1)//32 for a, b in blocks))
            self.assertTrue(all(len(f) == 8 for f in driver._frames(blocks)))
        self.assertEqual(driver.target_blocks(cfg, 3), ((0x0E, b"\x04"),))
        self.assertEqual(driver.target_blocks(cfg, 4), ((0x0F, b"\x05"),))
        self.assertEqual(driver.target_blocks(replace(cfg, buttons=(None,)*4 + (2,) + (None,)*4), 4), ((0x0F, b"\x02"),))
        self.assertEqual(driver.target_blocks(cfg, "SideButtons"), ((0x0E, b"\x04\x05"),))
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
        for target in (*range(9), "SideButtons", "DPI", "Polling", "Lighting"):
            with self.subTest(target=target):
                blocks = driver.target_blocks(config, target)
                self.assertTrue(all(base + len(data) <= 0x400 for base, data in blocks))
                if type(target) is int:
                    self.assertEqual([(base, len(data)) for base, data in blocks], [(8 + driver.ALT_BUTTON_SLOTS[target], 1)])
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

    def test_burst_blocks_and_apply(self):
        self.assertEqual(driver.BURST_SLOT, 4)
        self.assertEqual(driver.burst_slot(driver.PID), 4)
        self.assertEqual(driver.burst_slot(driver.ALT_PID), 7)
        for pid in (driver.PID, driver.ALT_PID):
            slot = driver.burst_slot(pid)
            for gun, limit in arsenal.MAX_SHOTS.items():
                for count in range(1, limit + 1):
                    with self.subTest(pid=hex(pid), gun=gun, count=count):
                        times = tuple(beats(gun, count))
                        blocks = driver.burst_blocks(times, pid=pid)
                        self.assertTrue(all(base // 32 == (base + len(data) - 1) // 32 for base, data in blocks))
                        data_blocks = blocks[:-2]
                        self.assertEqual([base for base, _ in data_blocks],
                                         [0x400 + 32 * i for i in range(len(data_blocks))])
                        raw = b"".join(data for _, data in data_blocks)
                        events = raw[2:]
                        self.assertEqual(raw[:2], b"\x01\x00")
                        self.assertEqual(len(events) % 2, 0)
                        record_addr, record = blocks[-2]
                        self.assertEqual(record_addr, 0xA0 + 10 * slot)
                        self.assertEqual(len(record), 10)
                        self.assertEqual(record[0], 0)
                        self.assertEqual(record[6], 4)
                        self.assertEqual(record[1] | (record[7] << 7), len(events) // 2)
                        self.assertEqual(blocks[-1], (8 + slot, b"\x0d"))

        self.assertEqual(
            driver.burst_blocks((0,), pid=driver.PID),
            ((0x400, bytes.fromhex("01 00 94 f1 01 f1")),
             (0xC8, bytes.fromhex("00 02 00 00 00 00 04 00 00 00")),
             (0x0C, bytes.fromhex("0d"))),
        )
        self.assertEqual(
            driver.burst_blocks((0, 103, 205), pid=driver.ALT_PID),
            ((0x400, bytes.fromhex("01 00 94 f1 53 f1 94 f1 52 f1 94 f1 01 f1")),
             (0xE6, bytes.fromhex("00 06 00 00 00 00 04 00 00 00")),
             (0x0F, bytes.fromhex("0d"))),
        )
        self.assertEqual(driver.burst_blocks((0, 147))[0][1], bytes.fromhex("01 00 94 f1 7f f1 94 f1 01 f1"))
        self.assertEqual(driver.burst_blocks((0, 148))[0][1], bytes.fromhex("01 00 94 f1 01 f1 7f 00 94 f1 01 f1"))
        self.assertEqual(driver.burst_blocks((0, 274))[0][1], bytes.fromhex("01 00 94 f1 7f f1 7f 00 94 f1 01 f1"))
        long_blocks = driver.burst_blocks((0, 667, 1334, 2001, 2668))
        self.assertGreater(len(long_blocks[:-2]), 1)

        self.assertEqual(
            driver.burst_blocks((0, 105, 211), (18, 22, 19), pid=driver.ALT_PID),
            ((0x400, bytes.fromhex("01 00 92 f1 57 f1 96 f1 54 f1 93 f1 01 f1")),
             (0xE6, bytes.fromhex("00 06 00 00 00 00 04 00 00 00")),
             (0x0F, bytes.fromhex("0d"))),
        )

        for bad in ([], [10], [0, 20], [0, 10001], [0, 100, 200, 300, 400, 500, 600]):
            with self.assertRaises(ValueError):
                driver.burst_blocks(bad)
        for bad_times, bad_holds in (((0,), (0,)), ((0,), (128,)), ((0,), (5, 5)), ((0, 10), (10, 5))):
            with self.assertRaises(ValueError):
                driver.burst_blocks(bad_times, bad_holds)

        pid_status = bytes([7]) + bytes(8) + bytes([3]) + bytes(6)
        for pid, pre_status in ((driver.PID, pid_status), (driver.ALT_PID, STATUS)):
            with patch.object(driver, "_open_collection") as op, patch.object(driver, "sleep"):
                device = op.return_value
                device.get_feature_report.side_effect = [pre_status, pre_status[:16]]
                device.send_feature_report.return_value = 8
                driver.apply_burst(pid, (0, 105), (19, 22))
                op.assert_called_once_with(pid)
                device.close.assert_called_once()
                self.assertEqual(device.get_feature_report.call_args_list[0].args,
                                 (7, 32 if pid == driver.ALT_PID else 16))
                self.assertEqual(device.get_feature_report.call_args_list[1].args, (7, 16))
                self.assertEqual([call.args[0] for call in device.send_feature_report.call_args_list],
                                 list(driver._frames(driver.burst_blocks((0, 105), (19, 22), pid=pid))))

        for pid, pre_status in ((driver.PID, pid_status), (driver.ALT_PID, STATUS)):
            with patch.object(driver, "_open_collection") as op, patch.object(driver, "sleep"):
                device = op.return_value
                device.get_feature_report.side_effect = [pre_status, pre_status[:16]]
                device.send_feature_report.return_value = 8
                driver.restore_forward(pid)
                self.assertEqual([call.args[0] for call in device.send_feature_report.call_args_list],
                                 list(driver._frames(((8 + driver.burst_slot(pid), b"\x05"),))))

        with patch.object(driver, "_open_collection") as op, patch.object(driver, "sleep"):
            device = op.return_value
            device.get_feature_report.side_effect = [STATUS, STATUS[:16]]
            device.send_feature_report.return_value = 8
            driver.repair_sides(driver.ALT_PID)
            self.assertEqual([call.args[0] for call in device.send_feature_report.call_args_list],
                             list(driver._frames(((0x0E, b"\x04\x05"),))))

        with self.assertRaises(ValueError):
            driver.apply_burst(0x9999, (0,))
        with patch.object(driver, "_open_collection") as op:
            op.return_value.get_feature_report.return_value = bytes(16)
            with self.assertRaises(OSError):
                driver.apply_burst(driver.PID, (0,))
            op.return_value.send_feature_report.assert_not_called()

    def test_burst_cycles_and_hold_repeat(self):
        cycles = (((0, 103, 205), (20, 20, 20), 395), ((0, 106, 211), (18, 22, 21), 408))
        for pid, rec_addr, btn_addr in ((driver.PID, 0xC8, 0x0C), (driver.ALT_PID, 0xE6, 0x0F)):
            blocks = driver.burst_cycles_blocks(cycles, pid=pid, hold_repeat=True)
            self.assertTrue(all(base // 32 == (base + len(data) - 1) // 32 for base, data in blocks))
            raw = b"".join(data for _, data in blocks[:-2])
            self.assertEqual(raw[:2], b"\x01\x00")
            self.assertEqual(blocks[-1], (btn_addr, b"\x0e"))
            r_addr, record = blocks[-2]
            self.assertEqual(r_addr, rec_addr)
            self.assertEqual(record[6], 0x04)
            event_count = (len(raw) - 2) // 2
            self.assertEqual(record[1], 0x80 | (event_count & 0x7F))
            self.assertEqual((record[1] & 0x7F) | (record[7] << 7), event_count)

        # Verify 395 ms reset on 20 ms last hold -> gap = 375 -> (121, F1) + 2x (127, 00).
        single = driver.burst_cycles_blocks((((0,), (20,), 395),), pid=driver.ALT_PID, hold_repeat=True)
        self.assertEqual(single[0][1], bytes.fromhex("01 00 94 f1 79 f1 7f 00 7f 00"))
        self.assertEqual(single[1], (0xE6, bytes.fromhex("00 84 00 00 00 00 04 00 00 00")))
        self.assertEqual(single[2], (0x0F, b"\x0e"))
        once = driver.burst_cycles_blocks((((0,), (20,), 395),), pid=driver.ALT_PID, hold_repeat=False)
        self.assertEqual(once[1], (0xE6, bytes.fromhex("00 04 00 00 00 00 04 00 00 00")))
        self.assertEqual(once[2], (0x0F, b"\x0d"))

        for bad in ((), (cycles[0],) * 7, (((0,), (20,), 20),), (((0,), (20,), 10001),)):
            with self.assertRaises(ValueError):
                driver.burst_cycles_blocks(bad)

        with patch.object(driver, "_open_collection") as op, patch.object(driver, "sleep"):
            device = op.return_value
            device.get_feature_report.side_effect = [STATUS, STATUS[:16]]
            device.send_feature_report.return_value = 8
            driver.apply_burst(driver.ALT_PID, cycles=cycles, hold_repeat=True)
            self.assertEqual([call.args[0] for call in device.send_feature_report.call_args_list],
                             list(driver._frames(driver.burst_cycles_blocks(cycles, pid=driver.ALT_PID, hold_repeat=True))))
