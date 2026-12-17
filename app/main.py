"""G5 Wired desktop editor. Only the Apply button schedules a write."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from queue import Empty
from tkinter import colorchooser, messagebox
import customtkinter as c

import driver
import macros
import profiles

from button_panel import ACTIONS, BUTTON_NAMES, MACRO_BUTTONS, ButtonPanel
from macro_panel import MacroPanel
from macro_runtime import Runtime
from macro_tray import Tray
from valorant import ValorantPanel
from theme import BG, CARD, FIELD, HOVER, TEXT, MUTED, MINT, WARN, label, button, menu

TABS = ["Performance", "Lighting", "Buttons", "Macros", "Valorant"]


def hexc(rgb):
    return "#%02X%02X%02X" % rgb


class App(c.CTk):
    def __init__(self):
        c.set_appearance_mode("dark")
        super().__init__(fg_color=BG)
        self.title("G5 Wired  /  EWEADN")
        self.geometry("900x670")
        self.minsize(790, 535)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.pending = self.checking = None
        self.online = False
        self.macro_runtime = Runtime()
        self.macro_panel = None
        self.tray = Tray()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.cfg = profiles.load()
        if not profiles.PROFILE.exists():
            profiles.save(self.cfg)
        header = c.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(18, 12))
        label(header, "G5", 28, MINT, True).pack(side="left")
        label(header, "EWEADN Wired", 19, TEXT, True).pack(side="left", padx=12)
        self.refresh = button(header, "Refresh", self.probe, 94)
        self.refresh.pack(side="right")
        self.status = label(header, "Checking device…", 14, MUTED)
        self.status.pack(side="right", padx=16)
        self.tabs = c.CTkSegmentedButton(self, values=TABS, command=self.render,
            fg_color=FIELD, selected_color="#26665D", selected_hover_color="#307D70",
            unselected_color=FIELD, unselected_hover_color=HOVER, height=40,
            font=("Segoe UI", 15, "bold"), text_color=TEXT)
        self.tabs.pack(fill="x", padx=28)
        self.tabs.set(TABS[0])
        footer = c.CTkFrame(self, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=28, pady=(0, 18))
        self.apply_btn = button(footer, "Apply to mouse", self.apply, 158, True)
        self.apply_btn.pack(side="right")
        self.apply_btn.configure(state="disabled")
        self.note = label(footer, "Local profile   /   Changes save automatically", 14, MUTED)
        self.note.pack(side="left")
        self.body = c.CTkScrollableFrame(self, fg_color=CARD, corner_radius=14,
                                        scrollbar_button_color=FIELD)
        self.body.pack(fill="both", expand=True, padx=28, pady=16)
        self.render(TABS[0])
        self.probe()
        self.after(50, self.poll)
        self.after(2500, self.tick)

    def render(self, tab):
        for widget in self.body.winfo_children():
            if widget is self.macro_panel:
                widget.pack_forget()
            else:
                widget.destroy()
        self.body._parent_canvas.yview_moveto(0)
        if tab in ("Macros", "Valorant"):
            self.apply_btn.pack_forget()
            self.note.pack_forget()
            if self.macro_panel is None:
                self.macro_panel = MacroPanel(self.body, self.macro_runtime, self.minimize_to_tray)
            self.panel = (ValorantPanel(self.body, self.open_preset, self.trigger_hint)
                          if tab == "Valorant" and hasattr(self.macro_panel, "library")
                          else self.macro_panel)
            self.panel.pack(fill="x", padx=20, pady=12)
            return
        self.apply_btn.pack(side="right")
        self.note.pack(side="left")
        if tab == "Buttons":
            self.panel = ButtonPanel(self.body, self)
            self.panel.pack(fill="x", padx=20, pady=12)
            return
        self.panel = c.CTkFrame(self.body, fg_color="transparent")
        self.panel.pack(fill="x", padx=20, pady=12)
        (self.performance, self.lighting)[TABS.index(tab)]()

    def trigger_hint(self, trigger):
        if not trigger:
            return "Save, then assign the preset to a mouse button in Buttons."
        occupied = self.macro_runtime.bindings.get(trigger)
        if occupied:
            return f"Already used by {occupied['name']}. This draft will open unbound."
        for index, (code, name) in MACRO_BUTTONS.items():
            if name == trigger:
                action = self.cfg.buttons[index]
                if action is None:
                    action = dict(driver.segments(driver.Config()))[7][1 + index] & 31
                if action != code:
                    return (f"{BUTTON_NAMES[index]} is set to {ACTIONS.get(action, 'Special')}. "
                            f"After saving, select this macro for {BUTTON_NAMES[index]} in Buttons "
                            "and apply to mouse.")
        return "Save in Macros. The background listener works globally and the original button action still runs."

    def open_preset(self, item):
        editor = self.macro_panel
        if not editor.may_discard():
            return
        item["name"] = editor.unique_name(item["name"])
        occupied = self.macro_runtime.bindings.get(item["trigger"])
        if occupied:
            item["trigger"] = ""
        self.tabs.set("Macros")
        self.render("Macros")
        editor.open_item(None, item)
        if occupied:
            editor.report(f"Already assigned to {occupied['name']}. Choose a free trigger before saving.", True)
        else:
            editor.report("Unsaved preset. Save to add it to the library. Triggers work globally when enabled.")

    def minimize_to_tray(self):
        if self.tray.ready:
            self.withdraw()
            return
        try:
            self.tray.start()
        except Exception as error:
            self.macro_panel.report(f"Could not open the system tray. {error}", True)

    def poll_macros(self):
        for message in self.macro_runtime.poll():
            if self.macro_panel is not None:
                self.macro_panel.sync_switch()
                self.macro_panel.report(message)
            if isinstance(self.panel, ButtonPanel):
                self.panel.sync_listener()
                if not self.macro_runtime.enabled:
                    self.panel.report(message)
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
                self.macro_panel.report(f"Could not open the system tray. {detail}", True)

    def row(self, pad=5):
        row = c.CTkFrame(self.panel, fg_color="transparent")
        row.pack(fill="x", pady=pad)
        return row

    def change(self, redraw=False, **values):
        updated = replace(self.cfg, **values)
        try:
            profiles.save(updated)
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not save profile", str(error), parent=self)
            self.render(self.tabs.get())
            return
        self.cfg = updated
        self.note.configure(text="Saved locally   /   Apply to update the mouse", text_color=MUTED)
        if redraw:
            self.render(self.tabs.get())

    def slot(self, field, i, value, redraw=False):
        items = list(getattr(self.cfg, field))
        items[i] = value
        self.change(redraw, **{field: tuple(items)})

    def performance(self):
        cfg = self.cfg
        row = self.row()
        label(row, "DPI stages", 20, TEXT, True).pack(side="left")
        menu(row, driver.RATES, cfg.hz, lambda v: self.change(hz=v), 104).pack(side="right")
        label(row, "Polling rate (Hz)", 14, MUTED).pack(side="right", padx=14)
        label(self.panel, "Choose the stage to activate on Apply. The header shows the live stage.",
              14, MUTED).pack(anchor="w", pady=(0, 7))
        colors, _ = profiles.palette(cfg)
        active = c.IntVar(self, value=cfg.active)
        for i, dpi in enumerate(cfg.stages):
            selected = i == cfg.active
            row = c.CTkFrame(self.panel, fg_color="#203835" if selected else "#202733",
                             corner_radius=10)
            row.pack(fill="x", pady=3)
            label(row, "●", 20, hexc(colors[i])).pack(side="left", padx=(18, 10))
            label(row, f"Stage {i+1}", 15, TEXT, True, width=90).pack(side="left")
            menu(row, driver.DPI, dpi, lambda v, i=i: self.slot("stages", i, v),
                 130).pack(side="left", padx=12, pady=9)
            label(row, "DPI", 13, MUTED).pack(side="left")
            radio = c.CTkRadioButton(row, text="Active", variable=active, value=i,
                fg_color=MINT, hover_color=MINT, border_color=MUTED, width=92,
                command=lambda i=i: self.change(True, active=i, enabled=self.cfg.enabled | 1 << i))
            radio.pack(side="right", padx=18)
            check = c.CTkCheckBox(row, text="Enabled", width=120, fg_color=MINT,
                hover_color="#42B498", checkmark_color=BG, checkbox_width=20, checkbox_height=20,
                command=lambda i=i: self.change(True, enabled=self.cfg.enabled ^ (1 << i)))
            if cfg.enabled & (1 << i):
                check.select()
            if selected:
                check.configure(state="disabled")
            check.pack(side="right", padx=16)
        label(self.panel, "Select another active stage before disabling the current one.",
              13, MUTED).pack(anchor="w", pady=(7, 0))

    def lighting(self):
        cfg = self.cfg
        row = self.row()
        for name, field, choices, width in (("Mode", "mode", driver.MODES, 190),
                ("Speed", "speed", range(1, 7), 90), ("Brightness", "brightness", range(1, 8), 90)):
            label(row, name, 14, MUTED).pack(side="left", padx=(0, 8))
            menu(row, choices, getattr(cfg, field), lambda v, k=field: self.change(**{k:v}),
                 width).pack(side="left", padx=(0, 18))
        label(self.panel, "Brightness dims all color-based modes by scaling RGB colors.",
              13, MUTED).pack(anchor="w")
        for field, title, colors in zip(("dpi_colors", "led_colors"),
                ("DPI stage colors", "LED colors"), profiles.palette(cfg)):
            label(self.panel, title, 18, TEXT, True).pack(anchor="w", pady=(18, 5))
            row = self.row()
            for i, rgb in enumerate(colors):
                box = c.CTkFrame(row, fg_color="transparent")
                box.pack(side="left", fill="x", expand=True, padx=4)
                color = hexc(rgb)
                swatch = c.CTkButton(box, text=str(i+1), width=78, height=54, fg_color=color,
                    hover=False, font=("Segoe UI", 17, "bold"),
                    text_color=BG if sum(a*b for a,b in zip(rgb,(299,587,114))) > 145000 else "#FFFFFF",
                    command=lambda k=field, n=i, v=color: self.pick(k, n, v))
                swatch.pack(fill="x")
                label(box, color, 13, MUTED).pack()
        label(self.panel, "Click a color to edit it. Constant mode follows the active DPI stage.",
              14, MUTED).pack(anchor="w", pady=(15, 0))
        label(self.panel, "The mouse stores 16 levels per channel. Effects may use different controls.",
              13, MUTED).pack(anchor="w")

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
            self.note.configure(text="Saved locally   /   Apply to update the mouse", text_color=MUTED)
        self.macro_runtime.set_library(saved)
        if self.macro_panel is not None:
            self.macro_panel.sync_triggers(saved)
        return saved

    def reset(self):
        if messagebox.askokcancel("Restore Factory Defaults",
                "Replace the local profile with Burst 1 defaults? Click Apply afterward to update the mouse.",
                parent=self):
            self.change(True, **vars(driver.Config()))

    def tick(self):
        self.probe()
        self.after(2500, self.tick)

    def probe(self):
        if self.pending is None and self.checking is None:
            self.checking = self.pool.submit(driver.probe)

    def apply(self):
        if self.pending or not self.online:
            return
        if self.cfg.buttons[0] not in (None, 1) and 1 not in self.cfg.buttons:
            if not messagebox.askyesno("No left click assigned",
                    "This profile has no left click. Apply it anyway?", parent=self):
                return
        self.snapshot = self.cfg
        self.apply_btn.configure(state="disabled", text="Applying...")
        self.refresh.configure(state="disabled")
        self.pending = self.pool.submit(driver.apply, self.snapshot)

    def poll(self):
        if self.poll_macros():
            return
        if self.checking and self.checking.done():
            try:
                pid, stage = self.checking.result()
                self.online = pid == driver.PID
                mode = "Connected" if self.online else f"USB {pid:04X}    /    Read-only"
                self.status.configure(text=f"●   {mode}    /    Stage {stage+1}",
                                      text_color=MINT if self.online else WARN)
            except Exception as error:
                self.online = False
                self.status.configure(text="●   Disconnected" if isinstance(error, OSError)
                                      else "●   HID unavailable", text_color=WARN)
            self.checking = None
            if not self.pending:
                self.apply_btn.configure(state="normal" if self.online else "disabled")
        if self.pending and self.pending.done():
            result, self.pending = self.pending, None
            self.apply_btn.configure(text="Apply to mouse")
            self.refresh.configure(state="normal")
            try:
                result.result()
                text = "Profile sent" if self.snapshot == self.cfg else "Profile sent   /   Newer edits saved locally"
                self.note.configure(text=text, text_color=MINT)
            except Exception as error:
                self.note.configure(text="Apply failed   /   Check the connection", text_color=WARN)
                messagebox.showerror("Apply failed", str(error), parent=self)
            self.probe()
        self.after(60, self.poll)

    def close(self):
        if self.pending:
            self.note.configure(text="Waiting for Apply to finish…", text_color=WARN)
            self.after(150, self.close)
            return
        self.macro_runtime.close()
        self.tray.close()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.destroy()


if __name__ == "__main__":
    try:
        App().mainloop()
    except Exception as error:
        messagebox.showerror("G5 Wired startup failed", str(error))
        raise
