"""Single-group hardware review, lighting palettes and a local practice pad."""
from time import monotonic
import tkinter as tk
import customtkinter as c

import driver
from button_panel import ButtonDetector
from macros import swipe
from theme import BG, FIELD, MINT, MUTED, TEXT, WARN, button, label, menu

PALETTES = {
    "Aurora": ((50, 255, 176), (31, 156, 255), (162, 62, 255)),
    "Ember": ((153, 0, 0), (255, 0, 0), (255, 34, 0), (255, 68, 0), (255, 119, 0), (255, 170, 0), (255, 238, 0)),
    "Lagoon": ((27, 59, 255), (25, 210, 255), (83, 255, 192)),
    "Sunset": ((255, 163, 67), (255, 55, 145), (107, 62, 255)),
}


def gradient(name, count):
    stops = PALETTES[name]
    result = []
    for i in range(count):
        t = (len(stops)-1) * i / (count - 1)
        k = min(int(t), len(stops)-2)
        result.append(tuple(round(a + (b-a)*(t-k)) for a, b in zip(stops[k], stops[k+1])))
    return tuple(result)


class MouseLab(c.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.start = None
        self.history = []
        label(self, "Button monitor", 16, TEXT, True).pack(anchor="w", pady=(0,6))
        self.detector = ButtonDetector(self)
        self.detector.pack(anchor="w", pady=4)
        self.pad = tk.Canvas(self, bg=BG, height=268, highlightthickness=0, cursor="crosshair")
        self.pad.pack(fill="both", expand=True, pady=12)
        self.pad.bind("<Configure>", self.reset_pad)
        self.pad.bind("<ButtonPress>", self.press)
        self.pad.bind("<B2-Motion>", self.move)
        self.pad.bind("<ButtonRelease-2>", self.release)
        self.output = label(self, "Waiting for a click", 16, MINT, True)
        self.output.pack(anchor="w")
        self.log = label(self, "", 13, MUTED)
        self.log.pack(anchor="w")
        label(self, "Hold middle click and swipe 80 px to test a gesture.", 13, MUTED).pack(anchor="w", pady=8)

    def reset_pad(self, _=None):
        p = self.pad
        p.delete("all")
        x, y = p.winfo_width()//2, p.winfo_height()//2
        for dx, dy, name in [(0,-94,"UP"), (0,94,"DOWN"), (-155,0,"LEFT"), (155,0,"RIGHT")]:
            p.create_text(x+dx, y+dy, text=name, fill=MUTED, font=("Segoe UI", 10, "bold"))
        p.create_oval(x-79, y-79, x+79, y+79, outline=FIELD, dash=(4, 5))
        p.create_text(x, y, text="Click or swipe", fill=MINT, font=("Segoe UI", 14, "bold"))

    def press(self, event):
        self.reset_pad()
        name = {1:"Left", 2:"Middle", 3:"Right"}.get(event.num, "Other")
        now = monotonic()
        gap = f"   ·   {round((now-self.history[-1][0])*1000)} ms since last press" if self.history else ""
        self.history = self.history[-7:] + [(now, name)]
        self.output.configure(text=name + " click" + gap)
        self.log.configure(text="   ·   ".join(s for _, s in self.history))
        if event.num == 2:
            self.start = event.x, event.y

    def move(self, event):
        if self.start:
            self.pad.delete("trace")
            self.pad.create_line(*self.start, event.x, event.y, fill=MINT, width=3, arrow="last", tags="trace")
            self.output.configure(text=self.direction(event))

    def direction(self, event):
        direction = swipe(self.start, (event.x, event.y))
        return "Middle swipe " + direction if direction else "Middle click   ·   Swipe farther in one direction"

    def release(self, event):
        if self.start:
            self.output.configure(text=self.direction(event))
            self.start = None
