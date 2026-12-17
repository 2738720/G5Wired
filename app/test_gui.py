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
    assert panel.switch.get() == 0 and not app.macro_runtime.enabled
    assert len(macros.load(path)) == 6
    assert not app.apply_btn.winfo_ismapped()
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
    with patch.object(main.messagebox, "askyesno", return_value=True):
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
    assert panel.badges[4].cget("text") == "Macro needs Forward"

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
    assert "OFF" in panel.listener.cget("text")

    with patch.object(app.macro_runtime, "get_backend", return_value=Mock(
            down=lambda _: False, listen=lambda _: ())):
        panel.toggle_listener()
        assert app.macro_runtime.bindings["middle"]["name"] == "Renamed smoke macro"
        assert app.macro_runtime.enabled and editor.switch.get() == 1
        assert "ON" in panel.listener.cget("text")
        panel.toggle_listener()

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
          patch.object(macros, "LIBRARY", Path(folder) / "macros.json")):
        path = Path(folder)/"user_profile.json"
        save, load = profiles.save, profiles.load
        with patch.object(profiles, "PROFILE", path), patch.object(profiles, "save", lambda cfg: save(cfg,path)), patch.object(profiles,"load", lambda: load(path)):
            app = main.App()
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
                assert "Stage 5" in app.status.cget("text")
                with patch.object(driver, "probe", return_value=(driver.ALT_PID, 2)):
                    app.probe()
                    pump(lambda: "Read-only" in app.status.cget("text"))
                    assert not app.online and app.apply_btn.cget("state") == "disabled"
                    app.apply()
                    assert app.pending is None and not mouse.frames
                app.probe()
                pump(lambda: app.online)
                for tab in main.TABS:
                    app.tabs.set(tab)
                    app.render(tab)
                    app.update()
                    print(tab, app.panel.winfo_width(), app.panel.winfo_reqwidth(),
                          app.panel.winfo_reqheight(), flush=True)
                panel = app.panel
                panel.weapon.set("Stinger")
                panel.update_preview()
                assert panel.sight.cget("state") == "disabled"
                panel.weapon.set("Vandal")
                panel.update_preview()
                app.open_preset(panel.item)
                app.update()
                assert app.macro_panel.draft()["steps"][0] == {"action": "hold_left", "value": 256}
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
                with patch.object(main.messagebox, "askokcancel", return_value=True):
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
