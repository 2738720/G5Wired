"""Weapon presets, preview and onboard burst controls."""
import json
from pathlib import Path
import random
from tempfile import NamedTemporaryFile
import tkinter as tk

import customtkinter as c
from PIL import ImageTk

from arsenal import COLUMNS, GUNS, icon
from storage import data_dir
from theme import BG, CARD, FIELD, MINT, MUTED, TEXT, WARN, button, label, menu

GREEN = "#75f5ce"
KEYS = ["Space", "F", "E", "Q", "V", "B", "C", "X", "Z", "F6", "F7", "F8", "F9"]


def beats(weapon, count):
    _, rate, magazine = GUNS[weapon]
    return [round(n * 1000 / rate) for n in range(min(count, magazine))]


def jitter_cap(rate):
    return min(8, max(3, round((1000 / rate) * 0.05)))


def burst_plan(weapon, count, jitter=False, rng=None):
    base = beats(weapon, count)
    if not jitter:
        return tuple(base), (20,) * len(base)
    rng = rng or random.SystemRandom()
    _, rate, _ = GUNS[weapon]
    cap = jitter_cap(rate)
    times = [0]
    holds = [rng.randint(18, 24) for _ in base]
    for i, (a, b) in enumerate(zip(base, base[1:])):
        dt = b - a
        extra = rng.randint(0, cap)
        times.append(min(10000, max(times[-1] + holds[i] + 1, times[-1] + dt + extra)))
    return tuple(times), tuple(holds)


class PracticeSettings:
    def __init__(self, path=None):
        self.path = path or data_dir() / "valorant_profile.json"
        self.weapon, self.key, self.count, self.auto_write, self.jitter = "Vandal", "Space", 3, True, True
        try:
            data = json.loads(self.path.read_text(encoding="utf8"))
            if data["weapon"] in GUNS and data["key"] in KEYS and type(data["count"]) is int and 1 <= data["count"] <= 6:
                self.weapon, self.key, self.count = data["weapon"], data["key"], data["count"]
                if "auto_write" in data and type(data["auto_write"]) is bool:
                    self.auto_write = data["auto_write"]
                if "jitter" in data and type(data["jitter"]) is bool:
                    self.jitter = data["jitter"]
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def save(self):
        data = dict(weapon=self.weapon, key=self.key, count=self.count,
                    auto_write=self.auto_write, jitter=self.jitter)
        with NamedTemporaryFile(dir=self.path.parent, delete=False) as temp:
            temp.write(json.dumps(data).encode())
        try:
            Path(temp.name).replace(self.path)
        finally:
            Path(temp.name).unlink(missing_ok=True)


class ValorantPanel(c.CTkFrame):
    def __init__(self, parent, settings, app):
        super().__init__(parent, fg_color="transparent")
        self.settings = settings
        self.app = app
        self.hover = None
        self.jobs = []
        self.images = {}
        self.rects = {}
        self.saved = True
        self.running = False
        self.down = False
        top = c.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(0,6))
        label(top, "ONBOARD BURST MACROS", 13, GREEN, True).pack(side="left")
        self.status = label(top, "", 13, MUTED)
        self.status.pack(side="right")
        self.grid_view = tk.Canvas(self, highlightthickness=0, bg=CARD, width=1, height=1)
        self.grid_view.pack(fill="both", expand=True)
        self.grid_view.bind("<Configure>", self.draw)
        self.grid_view.bind("<Motion>", self.motion)
        self.grid_view.bind("<Leave>", lambda _: self.highlight(None))
        self.grid_view.bind("<Button-1>", self.pick)
        controls = c.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", pady=(10,0))
        self.summary = label(controls, "", 15, GREEN, True)
        self.summary.pack(side="left")
        button(controls, "Preview", self.preview, 88).pack(side="right")
        for field, title, choices, width in (("key","Key",KEYS,94), ("count","Shots",range(1,7),66)):
            control = menu(controls, choices, getattr(settings,field),
                           lambda v, f=field: self.change(f,v), width)
            control.pack(side="right", padx=(6,12))
            label(controls, title, 13, MUTED).pack(side="right")
        self.track = tk.Canvas(self, highlightthickness=0, bg=CARD, height=8, width=1)
        self.track.pack(fill="x", pady=(10,4))
        self.track.bind("<Configure>", lambda _: self.paint_beats())
        self.hint = label(self, "", 13, MUTED)
        self.hint.pack(fill="x")
        hardware = c.CTkFrame(self, fg_color="transparent")
        hardware.pack(fill="x", pady=(8, 0))
        self.auto_write = c.CTkSwitch(hardware, text="Auto-write to Side Forward",
                                      command=self.toggle_auto_write,
                                      font=("Segoe UI Semibold", 13), text_color=TEXT,
                                      fg_color=FIELD, progress_color=MINT,
                                      button_color="#151922", button_hover_color=BG,
                                      switch_width=37, switch_height=20)
        self.auto_write.pack(side="left")
        if app.auto_burst:
            self.auto_write.select()
        self.jitter_switch = c.CTkSwitch(hardware, text="Subtle jitter",
                                         command=self.toggle_jitter,
                                         font=("Segoe UI Semibold", 13), text_color=TEXT,
                                         fg_color=FIELD, progress_color=MINT,
                                         button_color="#151922", button_hover_color=BG,
                                         switch_width=37, switch_height=20)
        self.jitter_switch.pack(side="left", padx=(16, 0))
        if app.burst_jitter:
            self.jitter_switch.select()
        button(hardware, "Restore Forward", app.restore_forward, 124).pack(side="right")
        button(hardware, "Write now", app.write_now, 96, True).pack(side="right", padx=(0, 8))
        self.device_status = label(self, "", 13, MUTED, wraplength=650, justify="left")
        self.device_status.pack(fill="x", pady=(4, 0))
        root = self.winfo_toplevel()
        self.bindings = [(event, root.bind(event, handler, add="+")) for event,handler in
                         (("<KeyPress>",self.press), ("<KeyRelease>",self.release), ("<FocusOut>",self.release))]
        self.refresh()
        self.show_device_status(app.burst_status, app.burst_tone)

    def toggle_auto_write(self):
        self.app.toggle_auto_burst(bool(self.auto_write.get()))

    def toggle_jitter(self):
        self.app.toggle_burst_jitter(bool(self.jitter_switch.get()))

    def show_device_status(self, text, tone=MUTED):
        self.device_status.configure(text=text, text_color=tone)
        if bool(self.auto_write.get()) != self.app.auto_burst:
            (self.auto_write.select if self.app.auto_burst else self.auto_write.deselect)()
        if bool(self.jitter_switch.get()) != self.app.burst_jitter:
            (self.jitter_switch.select if self.app.burst_jitter else self.jitter_switch.deselect)()

    def destroy(self):
        self.cancel()
        for event, ident in self.bindings:
            self.winfo_toplevel().unbind(event, ident)
        super().destroy()

    def press(self, event):
        if event.keysym.lower() == self.settings.key.lower() and not self.down and not event.state & 13:
            self.down = True
            self.preview()

    def release(self, event):
        if event.type == tk.EventType.FocusOut or event.keysym.lower() == self.settings.key.lower():
            self.down = False

    def show_status(self, running):
        self.running = running
        text = {None:"Game check unavailable", True:"Valorant running  /  Shortcuts paused",
                False:"Game closed  /  Auto-save on"}[running]
        if not self.saved:
            text = "Could not save selection"
        if self.status.cget("text") != text:
            self.status.configure(text=text)

    def pick(self, event):
        name = self.hit(event)
        if name:
            self.grid_view.focus_set()
            self.change("weapon", name)

    def change(self, field, value):
        previous = self.settings.weapon
        setattr(self.settings, field, value)
        self.down = False
        try:
            self.settings.save()
            self.saved = True
        except OSError:
            self.saved = False
        self.show_status(self.running)
        self.refresh()
        self.color(previous)
        self.color(self.settings.weapon)
        self.preview()
        if field in ("weapon", "count") and self.app.auto_burst:
            self.app.queue_burst()

    def hit(self, event):
        for name,(x,y,r,b) in self.rects.items():
            if x <= event.x <= r and y <= event.y <= b:
                return name

    def motion(self, event):
        self.highlight(self.hit(event))

    def highlight(self, name):
        if self.hover != name:
            old, self.hover = self.hover, name
            self.grid_view.configure(cursor="hand2" if name else "")
            self.color(old)
            self.color(name)

    def color(self, name):
        if name not in self.rects:
            return
        selected = name == self.settings.weapon
        hover = name == self.hover
        self.grid_view.itemconfigure(name, fill="#21665b" if selected else "#41535d" if hover else "#343942",
            outline=GREEN if selected else "#9cbcbf" if hover else "#484e58", width=2 if selected else 1)

    def draw(self, _=None):
        p = self.grid_view
        w, h = p.winfo_width(), p.winfo_height()
        if w < 200 or h < 150:
            return
        p.delete("all")
        self.images.clear()
        self.rects.clear()
        scale = min(self._get_widget_scaling(), h/340)
        gap, heading = round(5*scale), round(21*scale)
        font = ("Segoe UI Semibold", -round(12*scale))
        edges = [round(w*f) for f in (0,.192,.445,.728,1)]
        for col,groups in enumerate(COLUMNS):
            x = edges[col]+1
            r = edges[col+1]-1-(gap if col<3 else 0)
            rows = sum(len(names) for _,names in groups)
            step = (h+gap-heading*len(groups))/rows
            y = 0
            for title,names in groups:
                p.create_text((x+r)/2,y+heading*.43,text=title.upper(),fill="#c6d2d9",
                              font=("Segoe UI Semibold",-round(11*scale)))
                y += heading
                for name in names:
                    bottom = round(y+step-gap)-1
                    top = round(y)+1
                    self.rects[name] = (x,top,r,bottom)
                    p.create_rectangle(x,top,r,bottom,tags=(name,))
                    self.color(name)
                    cap = round(19*scale)
                    im = icon(name, int((r-x)*.84), max(6,bottom-top-cap-round(9*scale)))
                    self.images[name] = ImageTk.PhotoImage(im, master=p)
                    p.create_image((x+r)/2, (top+bottom-cap)/2+2, image=self.images[name])
                    price = GUNS[name][0]
                    p.create_text(x+7,bottom-cap/2-1,anchor="w",text=f"{price:,}" if price else "FREE",
                                  fill="#c6d2d9",font=("Segoe UI",-round(11*scale)))
                    p.create_text(r-7,bottom-cap/2-1,anchor="e",text=name.upper(),fill="white",font=font)
                    y += step

    def refresh(self):
        s = self.settings
        _, rate, mag = GUNS[s.weapon]
        self.times = beats(s.weapon, s.count)
        self.summary.configure(text=f"{s.weapon}   /   {rate:g} shots/s   /   {mag} rounds")
        jitter = f"(+0–{jitter_cap(rate)} ms jitter)" if self.app.burst_jitter else "exact"
        self.hint.configure(text=f"{s.key} previews {len(self.times)} {'beat' if len(self.times)==1 else 'beats'}"
                            f"  ·  {1000/rate:.1f} ms {jitter}  ·  Side Forward onboard burst")
        self.paint_beats()

    def cancel(self):
        for job in self.jobs:
            self.after_cancel(job)
        self.jobs.clear()

    def preview(self):
        self.cancel()
        self.paint_beats(0)
        for n,delay in enumerate(self.times[1:],1):
            self.jobs.append(self.after(delay,self.paint_beats,n))
        self.jobs.append(self.after(self.times[-1]+240,self.paint_beats))

    def paint_beats(self, active=None):
        p = self.track
        p.delete("all")
        width = (p.winfo_width()+4)/len(self.times)
        for i in range(len(self.times)):
            p.create_rectangle(i*width,1,(i+1)*width-4,7,outline="",
                               fill=GREEN if i==active else "#485362")
