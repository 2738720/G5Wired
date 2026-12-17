"""G5 Wired desktop editor."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from queue import Empty
from tkinter import colorchooser
import tkinter as tk
import customtkinter as c

import driver
import macros
import profiles

from button_panel import BUTTON_NAMES, ButtonPanel
from macro_panel import MacroPanel
from macro_runtime import Runtime
from macro_tray import Tray
from studio import MouseLab, gradient, PALETTES
from theme import RAIL, LINE, SELECT, Navigation
from side_buttons import SideButtons
from valorant import (
    ValorantPanel, PracticeSettings, burst_plan,
    repeat_burst_plan, reset_jitter_cap, reset_wait_ms,
)
from game_profile import game_running
from theme import BG, CARD, FIELD, HOVER, TEXT, MUTED, MINT, WARN, label, button, menu

TABS = ["Performance", "Lighting", "Buttons", "Mouse Lab", "Macros", "Valorant"]


def hexc(rgb):
    return "#%02X%02X%02X" % rgb


class App(c.CTk):
    def __init__(self):
        c.set_appearance_mode("dark")
        super().__init__(fg_color=BG)
        self.title("G5 Wired")
        scale = self._get_window_scaling()
        width = min(1120, int(self.winfo_screenwidth()/scale)-32)
        height = min(740, int(self.winfo_screenheight()/scale)-90)
        self.geometry(f"{width}x{height}")
        self.minsize(min(width, 990), min(height, 640))
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.pending = self.checking = None
        self.online = False
        self.pid = None
        self.macro_runtime = Runtime()
        self.practice_settings = PracticeSettings()
        self.auto_burst = self.practice_settings.auto_write
        self.burst_jitter = self.practice_settings.jitter
        self.burst_hold = self.practice_settings.hold_repeat
        self.burst_request = self.burst_inflight = None
        self.burst_tone = MUTED
        self.burst_status = (
            "Auto-write on · Click any gun or shot count to write to Side Forward."
            if self.auto_burst else
            "Auto-write is off. Turn it on or click Write now to program Side Forward."
        )
        self.game = None
        self.exit_pending = False
        self.sides = SideButtons(self.macro_runtime)
        self.macro_panel = None
        self.tray = Tray()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.cfg = profiles.load()
        if not profiles.PROFILE.exists():
            profiles.save(self.cfg)
        rail = c.CTkFrame(self, fg_color=RAIL, width=212, corner_radius=0)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        device = c.CTkFrame(rail, fg_color="transparent")
        device.pack(fill="x", padx=20, pady=(25, 26))
        c.CTkLabel(device, text="G5", width=44, height=44, corner_radius=12,
            fg_color="#284666", text_color="#a7d4ff", font=("Segoe UI Semibold", 20)).pack(side="left", padx=(0, 12))
        label(device, "EWEADN", 16, TEXT, True).pack(anchor="w")
        label(device, "G5 Wired", 13, MUTED).pack(anchor="w")
        self.tabs = Navigation(rail, TABS, self.render)
        self.tabs.pack(fill="x", padx=10)
        self.tabs.set(TABS[0])
        for index, name in enumerate(TABS, 1):
            self.bind(f"<Control-Key-{index}>", lambda _, name=name:self.tabs.activate(name, self.render))
        label(rail, "G5 Wired    1.4.3", 12, MUTED).pack(side="bottom", anchor="w", padx=22, pady=(4, 15))
        tray = button(rail, "Minimize to tray", self.minimize_to_tray)
        tray.pack(side="bottom", padx=16, fill="x", pady=(8, 10))
        self.listener_status = label(rail, "Off · Shortcuts paused", 12, MUTED)
        self.listener_status.pack(side="bottom", anchor="w", padx=20)
        self.shortcuts = c.CTkSwitch(rail, text="Macro shortcuts", command=self.toggle_shortcuts,
            font=("Segoe UI Semibold", 14), text_color=TEXT, fg_color=FIELD, progress_color=MINT,
            button_color="#151922", button_hover_color=BG, switch_width=37, switch_height=20)
        self.shortcuts.pack(side="bottom", anchor="w", padx=19, pady=(10,0))
        self.status = label(rail, "Checking device", 14, MUTED, True)
        self.status.pack(side="bottom", anchor="w", padx=22, pady=(8, 2))
        c.CTkFrame(rail, height=1, fg_color=LINE).pack(side="bottom", fill="x", padx=18)
        self.sheet = c.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.sheet.pack(fill="both", expand=True, padx=28, pady=(22, 20))
        header = c.CTkFrame(self.sheet, fg_color="transparent")
        header.pack(fill="x", pady=(0, 18))
        self.heading = label(header, "", 29, TEXT, True)
        self.heading.pack(side="left")
        self.footer = c.CTkFrame(self.sheet, fg_color="transparent")
        self.apply_btn = button(self.footer, "Apply", self.apply, 158, True)
        self.apply_btn.pack(side="right")
        self.apply_btn.configure(state="disabled")
        self.scope = menu(self.footer, ["DPI stages", "Polling rate"], "DPI stages",
                          lambda _: self.update_action(), 143)
        self.note = label(self.footer, "", 13, MUTED, wraplength=355, justify="left")
        self.note.pack(side="left")
        self.body = c.CTkFrame(self.sheet, fg_color=CARD, corner_radius=10, border_width=1, border_color=LINE)
        self.body.pack(fill="both", expand=True)
        self.reset_backup = None
        self.check_game()
        self.render(TABS[0])
        self.probe()
        self.after(50, self.poll)
        self.after(300, self.style_window)
        self.after(2500, self.tick)

    def style_window(self):
        import ctypes as ct
        import sys
        icon = driver.ROOT / "G5Wired.ico" if getattr(sys, "frozen", False) else driver.ROOT / "build" / "G5Wired.ico"
        if icon.exists():
            self.iconbitmap(str(icon))
        if not hasattr(ct, "windll"):
            return
        handle = ct.c_void_p(ct.windll.user32.GetParent(self.winfo_id()))
        # Windows 11 caption, rounded frame and border. Older systems ignore these.
        for attr, value in ((20,1),(33,2),(35,0x231c19),(34,0x473e3b)):
            ct.windll.dwmapi.DwmSetWindowAttribute(handle,attr,ct.byref(ct.c_uint(value)),4)

    def render(self, tab):
        self.update_pause()
        self.macro_runtime.practice = tab == "Mouse Lab"
        self.sync_shortcuts()
        if self.macro_runtime.practice:
            self.macro_runtime.stop()
        self.macro_runtime.swipe_start = None
        for widget in self.body.winfo_children():
            if widget is self.macro_panel:
                widget.pack_forget()
            else:
                widget.destroy()
        self.heading.configure(text=tab)
        self.note.configure(text="", text_color=MUTED)
        self.footer.pack_forget()
        if tab in ("Macros", "Valorant", "Mouse Lab"):
            if tab == "Mouse Lab":
                self.panel = MouseLab(self.body, self)
                self.panel.pack(fill="both", expand=True, padx=20, pady=16)
                return
            if tab == "Valorant":
                self.panel = ValorantPanel(self.body, self.practice_settings, self)
                self.panel.show_status(self.game)
            else:
                if self.macro_panel is None:
                    self.macro_panel = MacroPanel(self.body, self.macro_runtime, self.minimize_to_tray)
                self.panel = self.macro_panel
            self.panel.pack(fill="both", expand=True, padx=20, pady=16)
            return
        self.footer.pack(side="bottom", fill="x", before=self.body, pady=(16,0))
        self.update_action()
        if tab == "Buttons":
            self.panel = ButtonPanel(self.body, self)
            self.panel.pack(fill="both", expand=True, padx=20, pady=16)
            return
        self.panel = c.CTkFrame(self.body, fg_color="transparent")
        self.panel.pack(fill="both", expand=True, padx=20, pady=16)
        (self.performance, self.lighting)[TABS.index(tab)]()

    def check_game(self):
        try:
            found = game_running()
            # Allow one missing sample while the launcher hands off to the game.
            self.exit_pending = self.game is True and not found and not self.exit_pending
            self.game = found or self.exit_pending
        except OSError:
            self.game = None
            self.exit_pending = False
        if isinstance(getattr(self, "panel", None), ValorantPanel):
            self.panel.show_status(self.game)
        self.update_pause()
        self.after(500, self.check_game)

    def update_pause(self):
        reason = ""
        if self.game is None:
            reason = "Paused · Game check failed"
        elif self.game:
            reason = "Paused · Valorant running"
        elif self.tabs.get() == "Valorant" and self.tk.call("focus", "-displayof", self._w):
            reason = "Paused · Timing preview"
        try:
            self.macro_runtime.pause_for(reason)
        except Exception:
            self.listener_status.configure(text="Could not resume shortcuts", text_color=WARN)

    def minimize_to_tray(self):
        if self.tray.ready:
            self.withdraw()
            return
        try:
            self.tray.start()
        except Exception as error:
            self.listener_status.configure(text="Tray unavailable")

    def toggle_shortcuts(self):
        runtime = self.macro_runtime
        try:
            if self.shortcuts.get():
                runtime.set_library(macros.load())
                runtime.enable()
            else:
                runtime.disable()
        except Exception as error:
            runtime.disable()
            self.shortcuts.deselect()
            self.listener_status.configure(text="Could not start shortcuts", text_color=WARN)
            if isinstance(self.panel, (ButtonPanel, MacroPanel)):
                self.panel.report(str(error), True)
            return
        self.sync_shortcuts()

    def sync_shortcuts(self):
        runtime = self.macro_runtime
        if bool(self.shortcuts.get()) != runtime.requested:
            (self.shortcuts.select if runtime.requested else self.shortcuts.deselect)()
        status = "Off · Shortcuts paused"
        if runtime.pause_reason:
            status = runtime.pause_reason
        elif runtime.enabled:
            status = ("Mouse shortcuts paused" if runtime.practice else
                      "Playing macro" if runtime.active else "On · Active in all apps")
        if self.listener_status.cget("text") != status:
            self.listener_status.configure(text=status, text_color=MINT if runtime.enabled else MUTED)

    def poll_macros(self):
        self.update_pause()

        for message in self.macro_runtime.poll():
            if self.macro_panel is not None:
                self.macro_panel.report(message)
            if isinstance(self.panel, ButtonPanel):
                if not self.macro_runtime.enabled:
                    self.panel.report(message)
        self.sync_shortcuts()
        while True:
            try:
                action, detail = self.tray.events.get_nowait()
            except Empty:
                return False
            if action == "ready":
                self.tray.ready = True
                self.withdraw()
            elif action == "open":
                self.deiconify()
                self.lift()
            elif action == "stop":
                self.macro_runtime.stop()
            elif action == "quit":
                self.close()
                if not self.pending:
                    return True
            else:
                self.tray.icon = None
                self.listener_status.configure(text="Tray unavailable")

    def row(self, pad=5):
        row = c.CTkFrame(self.panel, fg_color="transparent")
        row.pack(fill="x", pady=pad)
        return row

    def change(self, redraw=False, **values):
        updated = replace(self.cfg, **values)
        try:
            profiles.save(updated)
        except (OSError, ValueError) as error:
            self.render(self.tabs.get())
            self.note.configure(text=str(error), text_color=WARN)
            return
        self.cfg = updated
        if "hz" in values:
            self.scope.set("Polling rate")
        elif {"stages","active","enabled"}.intersection(values):
            self.scope.set("DPI stages")
        self.update_action()
        self.note.configure(text="Saved locally", text_color=MUTED)
        if redraw:
            self.render(self.tabs.get())

    def slot(self, field, i, value, redraw=False):
        items = list(getattr(self.cfg, field))
        items[i] = value
        self.change(redraw, **{field: tuple(items)})

    def performance(self):
        cfg = self.cfg
        row = self.row(4)
        label(row, "Polling rate", 16, TEXT, True).pack(side="left")
        rates = c.CTkSegmentedButton(row, values=[f"{hz} Hz" for hz in driver.RATES],
            height=34, width=368, dynamic_resizing=False, corner_radius=7, fg_color=BG,
            unselected_color=BG, selected_color=SELECT, selected_hover_color=SELECT,
            unselected_hover_color=HOVER, font=("Segoe UI",14),
            command=lambda value: self.change(hz=int(value.split()[0])))
        rates.set(f"{cfg.hz} Hz")
        rates.pack(side="right")
        c.CTkFrame(self.panel, height=1, fg_color=LINE).pack(fill="x", pady=15)
        row = self.row(0)
        label(row, "DPI stages", 18, TEXT, True).pack(side="left")
        self.selection = label(row, f"{cfg.stages[cfg.active]:,} DPI selected", 14, MINT, True)
        self.selection.pack(side="right")
        grid = c.CTkFrame(self.panel, fg_color="transparent")
        grid.pack(fill="both", expand=True, pady=(12,0))
        for col in range(3):
            grid.columnconfigure(col, weight=1, uniform="col")
        for r in range(2):
            grid.rowconfigure(r, weight=1, uniform="row")
        colors, _ = profiles.palette(cfg)
        chosen = c.IntVar(self, value=cfg.active)
        for i, dpi in enumerate(cfg.stages):
            active = i == cfg.active
            enabled = cfg.enabled & (1<<i)
            bg = "#293a4e" if active else "#30333b"
            box = c.CTkFrame(grid, corner_radius=9, fg_color=bg,
                border_color=MINT if active else "#41454f", border_width=1, width=190, height=152)
            box.grid(row=i//3, column=i%3, sticky="nsew", padx=(0 if i%3==0 else 6,0 if i%3==2 else 6),
                     pady=(0,6) if i<3 else (6,0))
            line = c.CTkFrame(box, fg_color="transparent")
            line.pack(fill="x", padx=14, pady=(12,6))
            radio = c.CTkRadioButton(line, text=f"Stage {i+1}", variable=chosen, value=i,
                width=90, radiobutton_width=18, radiobutton_height=18, border_width_checked=5,
                border_width_unchecked=1, fg_color=MINT, hover_color=MINT, border_color=MUTED,
                text_color=TEXT if enabled else MUTED, font=("Segoe UI Semibold",14),
                command=lambda i=i:self.change(True,active=i,enabled=self.cfg.enabled | 1<<i))
            radio.pack(side="left")
            toggle = c.CTkSwitch(line, text="", width=40, switch_width=36, switch_height=19,
                fg_color="#535966", progress_color=MINT, button_color=BG, button_hover_color=FIELD,
                command=lambda i=i: self.change(True, enabled=self.cfg.enabled ^ (1<<i)))
            if enabled:
                toggle.select()
            if active:
                toggle.configure(state="disabled")
            toggle.pack(side="right")
            line = c.CTkFrame(box, fg_color="transparent")
            line.pack(fill="x", padx=14, expand=True)
            control = menu(line, driver.DPI, dpi, lambda v, i=i:self.slot("stages",i,v,True), 100)
            control.configure(font=("Segoe UI Semibold",23), height=38, fg_color=bg, button_color=bg)
            control.pack(side="left",expand=True,fill="x")
            label(line, "DPI", 13, MUTED).pack(side="right",padx=(4,0))
            levels = tuple(driver.DPI)
            slider = c.CTkSlider(box, from_=0, to=len(levels)-1, number_of_steps=len(levels)-1,
                width=125, height=18, button_length=2, button_corner_radius=10,
                fg_color="#515560", button_color=hexc(colors[i]), button_hover_color=TEXT,
                progress_color=hexc(colors[i]),
                command=lambda v,i=i,control=control:self.adjust_dpi(i, levels[round(v)], control))
            slider.set(levels.index(dpi))
            slider.pack(fill="x",padx=15,pady=(9,16))

    def adjust_dpi(self, i, value, control):
        if value != self.cfg.stages[i]:
            control.set(str(value))
            self.slot("stages", i, value)
            if i == self.cfg.active:
                self.selection.configure(text=f"{self.cfg.stages[i]:,} DPI selected")

    def lighting(self):
        cfg = self.cfg
        row = self.row(0)
        for name, field, choices, width in (("Effect", "mode", driver.MODES, 182),
                ("Speed", "speed", range(1, 7), 88), ("Brightness", "brightness", range(1, 8), 88)):
            label(row, name, 14, TEXT, True).pack(side="left", padx=(0,8))
            menu(row, choices, getattr(cfg, field), lambda v,k=field:self.change(True, **{k:v}),
                 width).pack(side="left", padx=(0,18))
        c.CTkFrame(self.panel, height=1, fg_color=LINE).pack(fill="x", pady=14)
        label(self.panel, "Palettes", 18, TEXT, True).pack(anchor="w")
        row = self.row(6)
        for i,name in enumerate(PALETTES):
            row.columnconfigure(i,weight=1,uniform="p")
            selected = cfg.mode=="Cycle Breathing" and cfg.led_colors == gradient(name,7)
            palette = c.CTkFrame(row,fg_color=FIELD,corner_radius=7,border_width=1,
                                 border_color=MINT if selected else HOVER)
            palette.grid(row=0,column=i,sticky="ew",padx=(0 if not i else 6,0 if i==3 else 6))
            strip = tk.Canvas(palette, height=32, width=90, highlightthickness=0,bg=FIELD,cursor="hand2")
            strip.pack(fill="x", padx=8,pady=(8,2))
            def draw(e, name=name):
                e.widget.delete("all")
                for x,col in enumerate(gradient(name,max(2,e.width))):
                    e.widget.create_line(x,0,x,e.height,fill=hexc(col))
            strip.bind("<Configure>",draw)
            strip.bind("<Button-1>",lambda e,n=name:self.pick_palette(n))
            ctl=button(palette,name,lambda n=name:self.pick_palette(n),width=80)
            ctl.configure(border_width=0, height=27, text_color=MINT if selected else TEXT)
            ctl.pack(fill="x",padx=3,pady=(0,3))
        for field, title, colors, previews in zip(("led_colors", "dpi_colors"),
                ("Cycle colors", "DPI colors"), reversed(profiles.palette(cfg)), reversed(profiles.palette(cfg,preview=True))):
            label(self.panel, title, 16, TEXT, True).pack(anchor="w",pady=(10,4))
            row = self.row(0)
            row.pack_configure(expand=True,fill="both")
            row.rowconfigure(0,weight=1)
            for i, rgb in enumerate(colors):
                row.columnconfigure(i,weight=1,uniform="swatch")
                preview = previews[i]
                swatch = c.CTkButton(row, text=str(i+1), width=64, height=46, fg_color=hexc(preview),
                    hover=False, corner_radius=7, font=("Segoe UI Semibold", 15),
                    text_color=BG if sum(a*b for a,b in zip(preview,(299,587,114))) > 145000 else "#FFFFFF",
                    command=lambda k=field,n=i,v=hexc(rgb):self.pick(k,n,v))
                swatch.grid(row=0,column=i,sticky="nsew",padx=(0 if i==0 else 4,0 if i==len(colors)-1 else 4))

    def pick_palette(self, name):
        self.change(True, mode="Cycle Breathing", dpi_colors=gradient(name, 6),
                    led_colors=gradient(name, 7))

    def pick(self, field, i, color):
        rgb, _ = colorchooser.askcolor(color=color, parent=self, title=f"Choose color {i+1}")
        if rgb is not None:
            self.slot(field, i, tuple(map(int, rgb)), True)

    def save_button_macros(self, items, index, code):
        previous = self.cfg
        if code is not None:
            buttons = list(previous.buttons)
            buttons[index] = code
            updated = replace(previous, buttons=tuple(buttons))
            if updated != previous:
                profiles.save(updated)
                self.cfg = updated
        try:
            saved = macros.save(items)
        except (OSError, ValueError) as error:
            if self.cfg != previous:
                try:
                    profiles.save(previous)
                except (OSError, ValueError) as restore_error:
                    raise OSError(f"Macro save failed. {error}\n"
                                  f"The local button profile changed. Undo failed. {restore_error}") from error
                self.cfg = previous
            raise
        if self.cfg != previous:
            self.note.configure(text="Macro saved", text_color=MUTED)
        self.macro_runtime.set_library(saved)
        if self.macro_panel is not None:
            self.macro_panel.sync_triggers(saved)
        return saved

    def reset(self):
        if self.reset_backup is None:
            self.reset_backup = self.cfg
            self.change(True, **vars(driver.Config()))
        else:
            previous, self.reset_backup = self.reset_backup, None
            self.change(True, **vars(previous))

    def update_action(self):
        if self.pending:
            return
        tab = self.tabs.get()
        scoped = self.pid == driver.ALT_PID
        if scoped and tab == "Performance":
            if not self.scope.winfo_manager():
                self.scope.pack(side="right", padx=(0,10))
        else:
            self.scope.pack_forget()
        text = "Apply profile"
        if scoped:
            text = {"Buttons":"Apply button", "Lighting":"Apply lighting",
                    "Performance":"Apply DPI" if self.scope.get()=="DPI stages" else "Apply polling"}.get(tab, "Apply")
        self.apply_btn.configure(text=text, state="normal" if self.online else "disabled")

    def tick(self):
        self.probe()
        self.after(2500, self.tick)

    def probe(self):
        if self.pending is None and self.checking is None:
            self.checking = self.pool.submit(driver.probe)

    def show_burst_status(self, text, tone=MUTED):
        self.burst_status = text
        self.burst_tone = tone
        if isinstance(self.panel, ValorantPanel):
            self.panel.show_device_status(text, tone)

    def save_auto_burst(self, enabled):
        self.auto_burst = bool(enabled)
        self.practice_settings.auto_write = self.auto_burst
        try:
            self.practice_settings.save()
        except OSError:
            pass

    def toggle_auto_burst(self, enabled):
        self.save_auto_burst(enabled)
        if self.auto_burst:
            if self.online:
                self.queue_burst()
            else:
                self.show_burst_status("Auto-write on · Connect a supported G5 Wired to write to Side Forward.")
        else:
            if self.burst_request is not None and self.burst_request[1] is not None:
                self.burst_request = None
            self.show_burst_status("Auto-write is off. Click Write now to send manually or Restore Forward to reset Side Forward.")

    def toggle_burst_hold(self, enabled):
        self.burst_hold = bool(enabled)
        self.practice_settings.hold_repeat = self.burst_hold
        try:
            self.practice_settings.save()
        except OSError:
            pass
        if isinstance(self.panel, ValorantPanel):
            self.panel.refresh()
        if self.auto_burst and self.online:
            self.queue_burst()

    def toggle_burst_jitter(self, enabled):
        self.burst_jitter = bool(enabled)
        self.practice_settings.jitter = self.burst_jitter
        try:
            self.practice_settings.save()
        except OSError:
            pass
        if isinstance(self.panel, ValorantPanel):
            self.panel.refresh()
        if self.auto_burst and self.online:
            self.queue_burst()

    def write_now(self):
        self.queue_burst()

    def queue_burst(self):
        if not self.online:
            self.show_burst_status("Saved locally · Connect a supported G5 Wired to write to Side Forward.")
            return
        settings = self.practice_settings
        if self.burst_hold:
            cycles = repeat_burst_plan(settings.weapon, settings.count, jitter=self.burst_jitter)
            min_reset = reset_wait_ms(settings.weapon, settings.count)
            shots = len(cycles[0][0])
            reset_str = (f"{min_reset}–{min_reset + reset_jitter_cap(min_reset)} ms reset"
                         if self.burst_jitter else f"{min_reset} ms reset")
            name = f"{settings.weapon} · {shots}-shot hold ({reset_str})"
            self.burst_request = (self.pid, cycles, True, name)
        else:
            times, holds = burst_plan(settings.weapon, settings.count, jitter=self.burst_jitter)
            name = f"{settings.weapon} · {len(times)} shots"
            if len(times) > 1 and self.burst_jitter:
                gaps = ", ".join(str(b - a) for a, b in zip(times, times[1:]))
                name += f" ({gaps} ms)"
            self.burst_request = (self.pid, (times, holds), False, name)
        self.show_burst_status(f"Queued {name} for Side Forward…")

    def restore_forward(self):
        self.save_auto_burst(False)
        if self.online:
            self.burst_request = (self.pid, None, False, "Side Forward")
            self.show_burst_status("Restore Forward queued…")
        else:
            self.burst_request = None
            self.show_burst_status("Connect the mouse to restore Side Forward.")

    def write_burst(self):
        if not self.burst_request or self.pending or self.checking:
            return
        pid, payload, hold_repeat, name = self.burst_request
        self.burst_request = None
        if pid != self.pid or not self.online:
            self.show_burst_status("Connect a supported G5 Wired to write to Side Forward.")
            return
        self.burst_inflight = (payload, name)
        self.apply_btn.configure(state="disabled", text="Applying...")
        if isinstance(self.panel, ButtonPanel):
            self.panel.sync_sides()
        self.show_burst_status(f"Writing {name} to Side Forward…")
        if payload is None:
            self.pending = self.pool.submit(driver.restore_forward, pid)
        elif hold_repeat:
            self.pending = self.pool.submit(driver.apply_burst, pid, cycles=payload, hold_repeat=True)
        else:
            times, holds = payload
            self.pending = self.pool.submit(driver.apply_burst, pid, times, holds)

    def finish_burst(self, result):
        payload, name = self.burst_inflight
        self.burst_inflight = None
        try:
            result.result()
        except Exception as error:
            self.auto_burst = False
            self.burst_request = None
            self.show_burst_status(f"USB write failed · {error}", WARN)
            return
        if payload is None:
            self.show_burst_status("Side Forward restored to Forward", MINT)
        else:
            self.show_burst_status(f"{name} · Written to Side Forward", MINT)

    def fix_sides(self):
        if self.pending or not self.online or self.pid != driver.ALT_PID:
            return
        self.burst_request = None
        self.snapshot = self.cfg
        self.sent = "Side buttons"
        self.apply_btn.configure(state="disabled", text="Applying...")
        if isinstance(self.panel, ButtonPanel):
            self.panel.sync_sides()
        self.note.configure(text="Fixing native Side Back & Side Forward…", text_color=MUTED)
        self.pending = self.pool.submit(driver.repair_sides, self.pid)

    def apply(self):
        if self.pending or not self.online or self.tabs.get() not in TABS[:3]:
            return
        self.snapshot = self.cfg
        self.sent = "Profile"
        task = (driver.apply, self.snapshot)
        target = None
        if self.pid == driver.ALT_PID:
            tab = self.tabs.get()
            if tab == "Buttons":
                target = self.panel.selected
                if target is None:
                    self.note.configure(text="Select a button to apply", text_color=MUTED)
                    return
            else:
                target = "Lighting" if tab == "Lighting" else ("DPI" if self.scope.get()=="DPI stages" else "Polling")
            task = (driver.apply_target, self.snapshot, target)
            self.sent = BUTTON_NAMES[target] if isinstance(target, int) else target
        elif self.cfg.buttons[0] not in (None, 1) and 1 not in self.cfg.buttons:
            self.note.configure(text="Assign a left click first", text_color=WARN)
            return
        if self.pid == driver.PID or target == driver.BURST_SLOT:
            self.burst_request = None
            self.show_burst_status("Apply replaces Side Forward · Click a gun or Write now to re-send burst.")
        self.apply_btn.configure(state="disabled", text="Applying...")
        if isinstance(self.panel, ButtonPanel):
            self.panel.sync_sides()
        self.pending = self.pool.submit(*task)

    def poll(self):
        if self.poll_macros():
            return
        if self.checking and self.checking.done():
            previous_pid = self.pid
            try:
                pid, stage = self.checking.result()
                self.pid = pid
                self.online = True
                mode = f"Connected · Stage {stage+1}" if pid == driver.PID else "Connected"
                self.status.configure(text=f"●  {mode}", text_color=MINT)
            except Exception as error:
                self.online = False
                self.pid = None
                self.status.configure(text="●   Disconnected" if isinstance(error, OSError)
                                      else "●   HID unavailable", text_color=MUTED)
            self.checking = None
            if self.pid != previous_pid:
                if self.burst_request and self.burst_request[0] != self.pid:
                    self.burst_request = None
                if not self.burst_inflight:
                    if self.online:
                        self.show_burst_status(
                            "Auto-write on · Click any gun or shot count to write to Side Forward."
                            if self.auto_burst else
                            "Auto-write is off. Turn it on or click Write now to program Side Forward."
                        )
                    else:
                        self.show_burst_status("Connect a supported G5 Wired to write burst macros to Side Forward.")
            self.sides.update(self.pid)
            if isinstance(self.panel, ButtonPanel):
                if self.pid != previous_pid:
                    self.panel.refresh()
                self.panel.sync_sides()
            self.update_action()
        if self.pending and self.pending.done():
            result, self.pending = self.pending, None
            self.update_action()
            if self.burst_inflight:
                self.finish_burst(result)
            else:
                try:
                    result.result()
                    text = f"{self.sent} sent"
                    if self.snapshot != self.cfg:
                        text += "   /   Newer edits saved locally"
                    self.note.configure(text=text, text_color=MINT)
                    if self.sent == "Side buttons" and isinstance(self.panel, ButtonPanel):
                        self.panel.report("Side Back and Side Forward set to native Back / Forward.", False)
                except Exception as error:
                    self.note.configure(text=str(error), text_color=WARN)
            if isinstance(self.panel, ButtonPanel):
                self.panel.sync_sides()
            self.probe()
        self.write_burst()
        self.after(60, self.poll)

    def close(self):
        if self.pending:
            self.note.configure(text="Waiting for Apply to finish…", text_color=WARN)
            if self.burst_inflight:
                self.show_burst_status("Waiting for mouse write to finish…", WARN)
            self.after(150, self.close)
            return
        self.sides.close()
        self.macro_runtime.close()
        self.tray.close()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
