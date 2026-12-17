"""Desktop smoke test with a fake HID and a temporary local profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from time import monotonic
import driver
import main
import macros
import profiles
from theme import MINT


class Mouse:
    def __init__(self):
        self.frames = []
        self.connected = True

    def get_feature_report(self, report, length):
        if not self.connected:
            raise OSError("Disconnected")
        assert (report, length) == (7, 16)
        return bytes([7])+bytes(8)+bytes([4])+bytes(6)

    def send_feature_report(self, frame):
        self.frames.append(frame)
        return len(frame)

    def close(self):
        pass


def check_macros(app, path):
    panel = app.macro_panel
    assert app.shortcuts.get() == 0 and not app.macro_runtime.enabled
    assert len(macros.load(path)) == 6
    assert not app.apply_btn.winfo_ismapped()
    app.update()
    panel.add_button._canvas.event_generate("<Enter>")
    app.update()
    assert "after the last step" in panel.help.cget("text")
    panel.new()
    panel.set_entry(panel.name, "GUI smoke macro")
    panel.set_entry(panel.value, "Ctrl+C")
    panel.edit_step(False)
    panel.action.set("Delay (ms)")
    panel.change_action("Delay (ms)")
    panel.set_entry(panel.value, "100")
    panel.edit_step(False)
    panel.set_entry(panel.value, "250")
    panel.edit_step(True)
    panel.trigger.set("Keyboard hotkey")
    panel.show_hotkey("Keyboard hotkey")
    panel.set_entry(panel.hotkey, "Ctrl+F8")
    app.update()
    assert panel.hotkey.winfo_ismapped()
    panel.dry_run()
    assert "250 ms" in panel.notice.cget("text")
    panel.save()
    app.tabs.set("Performance")
    app.render("Performance")
    app.tabs.set("Macros")
    app.render("Macros")
    app.update()
    saved = macros.load(path)[-1]
    assert app.macro_panel is panel and panel.draft() == saved
    assert saved["trigger"] == "keyboard:ctrl+f8"
    assert saved["steps"][-1]["value"] == 250
    panel.set_entry(panel.name, "Renamed smoke macro")
    panel.save()
    panel.duplicate()
    panel.save()
    assert macros.load(path)[-1]["name"] == "Renamed smoke macro copy"
    assert macros.load(path)[-1]["trigger"] == ""
    panel.delete()
    assert macros.load(path)[-1]["name"] == "Renamed smoke macro"


def check_buttons(app, path):
    editor = app.macro_panel
    editor.open_item(0)
    editor.set_trigger("x2")
    editor.save()
    editor.open_item(len(editor.items) - 1)
    editor.set_entry(editor.name, "Retain this unsaved name")
    app.tabs.set("Buttons")
    app.render("Buttons")
    app.focus_force()
    app.update()
    panel = app.panel
    assert len(panel.menus) == len(panel.diagram.callouts) == 9
    assert panel.menus[4].get() == "Default · Special"
    assert "Side Forward is set to" in panel.notice.cget("text") and "starts on Forward" in panel.notice.cget("text")

    _, _, circle, number = panel.diagram.callouts[1]
    x, y = map(int, panel.diagram.coords(number))
    panel.diagram.event_generate("<Motion>", x=x, y=y)
    panel.diagram.event_generate("<Button-1>", x=x, y=y)
    app.update()
    assert panel.selected == 1
    assert app.focus_get().master is panel.menus[1]
    assert panel.diagram.itemcget(circle, "fill") == MINT
    panel.rows[3].event_generate("<Enter>")
    assert panel.diagram.itemcget(panel.diagram.callouts[3][2], "fill") == MINT

    for pressed in panel.detector.indicators:
        with patch.object(panel.detector, "key_state", side_effect=lambda code: 0x8000 if code == pressed else 0):
            panel.detector.event_generate("<Enter>")
            for code, (box, _) in panel.detector.indicators.items():
                assert (panel.detector.itemcget(box, "fill") == MINT) == (code == pressed)
            panel.detector.event_generate("<Leave>")
            assert panel.detector.job is None

    panel.menus[1]._dropdown_callback("Macro · Renamed smoke macro")
    assert profiles.load().buttons[1] == 2
    assert macros.load(path)[-1]["trigger"] == "middle"
    assert editor.draft()["name"] == "Retain this unsaved name"
    assert editor.draft()["trigger"] == "middle"
    assert not app.shortcuts.get()

    with patch.object(app.macro_runtime, "get_backend", return_value=Mock(
            down=lambda _: False, listen=lambda _: ())):
        app.shortcuts.toggle()
        assert app.macro_runtime.bindings["middle"]["name"] == "Renamed smoke macro"
        assert app.macro_runtime.enabled and app.shortcuts.get() == 1
        assert "Active in all apps" in app.listener_status.cget("text")
        app.shortcuts.toggle()

    panel.menus[4]._dropdown_callback("Macro · Renamed smoke macro")
    assert profiles.load().buttons[4] == 5
    assert macros.load(path)[-1]["trigger"] == "x2"
    assert macros.load(path)[0]["trigger"] == ""
    assert "Media Play/Pause was unbound" in panel.notice.cget("text")
    assert panel.menus[1].get() == "Middle click"
    panel.menus[4]._dropdown_callback("Macro · Media Play/Pause")
    assert macros.load(path)[0]["trigger"] == "x2"
    assert macros.load(path)[-1]["trigger"] == ""
    panel.menus[4]._dropdown_callback("Remove macro binding")
    assert not app.macro_runtime.bindings
    assert panel.menus[4].get() == "Forward"

    previous = app.cfg
    with patch.object(macros, "save", side_effect=OSError("Simulated write failure")):
        panel.menus[3]._dropdown_callback("Macro · Media Play/Pause")
    assert app.cfg == profiles.load() == previous
    assert panel.notice.cget("text") == "Simulated write failure"


def check():
    mouse = Mouse()
    with (TemporaryDirectory() as folder, patch.object(driver, "_open_g5", return_value=mouse),
          patch.object(main.SideButtons, "update"),
          patch.object(main, "game_running", return_value=False),
          patch("valorant.data_dir", return_value=Path(folder)),
          patch.object(driver, "_open_collection", side_effect=AssertionError("Unexpected HID access")),
          patch.object(macros, "LIBRARY", Path(folder) / "macros.json")):
        path = Path(folder)/"user_profile.json"
        save, load = profiles.save, profiles.load
        with patch.object(profiles, "PROFILE", path), patch.object(profiles, "save", lambda cfg: save(cfg,path)), patch.object(profiles,"load", lambda: load(path)):
            app = main.App()
            app.geometry("990x640")
            errors = []
            app.report_callback_exception = lambda *args: errors.append(args)
            def pump(condition):
                deadline = monotonic()+4
                while not condition() and monotonic()<deadline:
                    app.update()
                assert not errors, errors
                assert condition()
            try:
                pump(lambda: app.online)
                assert app.auto_burst and app.burst_request is None and not mouse.frames
                assert "Stage 5" in app.status.cget("text")
                with patch.object(driver, "probe", return_value=(driver.ALT_PID, None)):
                    app.probe()
                    pump(lambda: app.pid == driver.ALT_PID)
                    assert app.online and app.apply_btn.cget("state") == "normal"
                    app.tabs.set("Buttons")
                    app.render("Buttons")
                    assert app.panel.menus[3].get() == "Default · Back"
                    assert app.panel.menus[4].get() == "Default · Forward"
                    assert app.panel.fix_btn.cget("state") == "normal"
                    app.apply()
                    assert app.pending is None and not mouse.frames
                    app.panel.select(4)
                    with patch.object(driver, "apply_target") as write:
                        app.apply()
                        pump(lambda: app.pending is None)
                        write.assert_called_once_with(app.cfg, 4)
                    with patch.object(driver, "repair_sides") as fix:
                        app.fix_sides()
                        pump(lambda: app.pending is None)
                        fix.assert_called_once_with(driver.ALT_PID)
                    assert "fixed" not in app.panel.notice.cget("text") or "native Back / Forward" in app.panel.notice.cget("text")
                    pump(lambda: app.checking is None)
                app.probe()
                pump(lambda: app.pid == driver.PID)
                for tab in main.TABS:
                    app.tabs.set(tab)
                    app.render(tab)
                    app.update()
                    if tab == "Macros":
                        app.macro_panel.set_trigger("keyboard:ctrl+x")
                        app.update()
                        assert app.panel.notice.winfo_ismapped()
                        assert app.panel.winfo_reqheight() <= app.panel.winfo_height()
                        app.macro_panel.set_trigger("")
                    assert app.panel.winfo_reqwidth() <= app.panel.winfo_width()
                    assert app.panel.winfo_reqheight() <= app.panel.winfo_height()
                    if tab == "Lighting":
                        app.pick_palette("Sunset")
                        app.update()
                        assert app.cfg.mode == "Cycle Breathing"
                        assert app.cfg.led_colors[0] == (255, 163, 67)
                        assert profiles.load() == app.cfg
                    print(tab, app.panel.winfo_width(), app.panel.winfo_reqwidth(),
                          app.panel.winfo_reqheight(), flush=True)
                panel = app.panel
                assert len(panel.rects) == 12 and len(panel.disabled_rects) == 8
                assert panel.auto_write.get() == 1 and panel.hold_switch.get() == 1 and panel.jitter_switch.get() == 1
                with (patch.object(driver, "apply_burst") as write_burst,
                      patch.object(driver, "restore_forward") as restore_burst):
                    for disabled in ("Outlaw", "Odin", "Bucky"):
                        dx, dy, dr, db = panel.disabled_rects[disabled]
                        panel.grid_view.event_generate("<Button-1>", x=(dx + dr) // 2, y=(dy + db) // 2)
                        app.update()
                        assert panel.settings.weapon == "Vandal" and write_burst.call_count == 0
                    sx, sy, sr, sb = panel.rects["Sheriff"]
                    panel.grid_view.event_generate("<Button-1>", x=(sx + sr) // 2, y=(sy + sb) // 2)
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert write_burst.call_count == 1
                    assert panel.count_menu.cget("state") == "disabled"
                    assert panel.count_menu.cget("values") == ["1"] and panel.count_menu.get() == "1"
                    assert "Sheriff · 1-shot hold" in panel.device_status.cget("text")
                    assert "Locked to 1" in panel.summary.cget("text")
                    for times, holds, reset_ms in write_burst.call_args.kwargs["cycles"]:
                        assert times == (0,) and 770 <= reset_ms <= 792
                    px, py, pr, pb = panel.rects["Phantom"]
                    panel.grid_view.event_generate("<Button-1>", x=(px + pr) // 2, y=(py + pb) // 2)
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert write_burst.call_count == 2
                    assert panel.count_menu.cget("state") == "normal"
                    assert panel.count_menu.cget("values") == ["1", "2", "3", "4"] and panel.count_menu.get() == "3"
                    panel.count_menu._dropdown_callback("4")
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert write_burst.call_count == 3 and panel.settings.count == 4
                    assert write_burst.call_args.args == (driver.PID,)
                    assert write_burst.call_args.kwargs["hold_repeat"] is True
                    cycles = write_burst.call_args.kwargs["cycles"]
                    assert len(cycles) == 5
                    for times, holds, reset_ms in cycles:
                        assert times[0] == 0 and len(times) == 4
                        assert len(holds) == 4 and all(18 <= h <= 24 for h in holds)
                        assert 390 <= reset_ms <= 406
                    assert "Phantom · 4-shot hold" in panel.device_status.cget("text")
                    assert "Written to Side Forward" in panel.device_status.cget("text")
                    vx, vy, vr, vb = panel.rects["Vandal"]
                    panel.grid_view.event_generate("<Button-1>", x=(vx + vr) // 2, y=(vy + vb) // 2)
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert write_burst.call_count == 4 and panel.settings.count == 2
                    assert panel.count_menu.cget("values") == ["1", "2", "3"] and panel.count_menu.get() == "2"
                    panel.grid_view.event_generate("<Button-1>", x=(px + pr) // 2, y=(py + pb) // 2)
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert write_burst.call_count == 5 and panel.settings.count == 4
                    panel.change("key", "F7")
                    app.update()
                    assert write_burst.call_count == 5
                    assert panel.times == [0, 91, 182, 273] and panel.settings.weapon == "Phantom"
                    assert main.PracticeSettings().key == "F7"
                    panel.jitter_switch.deselect()
                    panel.toggle_jitter()
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert not app.burst_jitter and not main.PracticeSettings().jitter
                    assert write_burst.call_count == 6
                    assert write_burst.call_args_list[-1].kwargs == {
                        "cycles": (((0, 91, 182, 273), (20, 20, 20, 20), 390),), "hold_repeat": True,
                    }
                    panel.hold_switch.deselect()
                    panel.toggle_hold()
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert not app.burst_hold and not main.PracticeSettings().hold_repeat
                    assert write_burst.call_count == 7
                    assert write_burst.call_args_list[-1].args == (driver.PID, (0, 91, 182, 273), (20, 20, 20, 20))
                    panel.change("count", 1)
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert write_burst.call_args_list[-1].args == (driver.PID, (0,), (20,))
                    panel.auto_write.deselect()
                    panel.toggle_auto_write()
                    assert not app.auto_burst and not main.PracticeSettings().auto_write
                    panel.grid_view.event_generate("<Button-1>", x=(vx+vr)//2, y=(vy+vb)//2)
                    app.update()
                    assert write_burst.call_count == 8
                    app.write_now()
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert write_burst.call_count == 9 and write_burst.call_args_list[-1].args == (driver.PID, (0, 103), (20, 20))
                    panel.change("count", 3)
                    app.update()
                    assert write_burst.call_count == 9
                    app.restore_forward()
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    restore_burst.assert_called_once_with(driver.PID)
                    assert "Side Forward restored to Forward" in panel.device_status.cget("text")
                    panel.auto_write.select()
                    panel.toggle_auto_write()
                    pump(lambda: app.pending is None and app.burst_request is None and app.burst_inflight is None)
                    assert write_burst.call_count == 10
                    assert write_burst.call_args_list[-1].args == (driver.PID, (0, 103, 205), (20, 20, 20))
                app.tabs.set("Macros")
                app.render("Macros")
                app.update()
                app.macro_panel.open_item(0)
                check_macros(app, macros.LIBRARY)
                check_buttons(app, macros.LIBRARY)
                app.tabs.set("Performance")
                app.render("Performance")
                app.change(mode="Neon", speed=6, brightness=4, active=2, hz=500)
                app.slot("buttons", 4, 5)
                app.slot("dpi_colors", 3, (5, 200, 255))
                assert load(path) == app.cfg and not mouse.frames
                app.apply()
                ticks = []
                app.after(100, lambda: ticks.append(bool(app.pending)))
                pump(lambda: app.pending is None)
                assert ticks == [True] and tuple(mouse.frames) == driver.reports(app.cfg)
                app.reset()
                assert load(path) == driver.Config() and len(mouse.frames) == 753
                mouse.connected = False
                pump(lambda: not app.online)
                mouse.connected = True
                app.probe()
                pump(lambda: app.online)
                print("GUI smoke passed", flush=True)
            finally:
                app.close()


if __name__ == "__main__":
    check()
