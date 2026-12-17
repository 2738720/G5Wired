"""Physical button assignments and Windows button identification."""
from ctypes import WinDLL, c_short
from time import monotonic
import tkinter as tk

import customtkinter as c

import driver
import macros
from theme import BG, CARD, FIELD, HOVER, MINT, MUTED, TEXT, WARN, button, label, menu

# Hardware order comes from MouseA DeviceFeature.ini [KEYMAP], not the
# vendor's Click0…Click8 UI order. K9 maps to slot 7, outside KeyNum=8.
BUTTON_NAMES = ("Left Click", "Middle Click", "Right Click", "Side Back",
                "Side Forward", "DPI Down", "Extra / Unused", "DPI Up", "Fire Button")
ACTIONS = {0: "Disabled", 1: "Left click", 2: "Middle click", 3: "Right click",
           4: "Back", 5: "Forward", 6: "Cycle DPI", 7: "Show desktop",
           8: "Double click", 9: "Fire", 11: "DPI up", 12: "DPI down",
           16: "Toggle LEDs", 20: "Fn", 21: "Cycle lighting",
           23: "Profile 1", 24: "Profile 2", 25: "Profile 3", 26: "Profile 4"}
MACRO_BUTTONS = {1: (2, "middle"), 3: (4, "x1"), 4: (5, "x2"), 8: (2, "middle")}
REMOVE_MACRO = "Remove macro binding"
WINDOWS_BUTTONS = ((0x01, "Left", 72), (0x04, "Middle", 80), (0x02, "Right", 72),
                   (0x05, "Back / XButton1", 130), (0x06, "Forward / XButton2", 150))


class MouseDiagram(tk.Canvas):
    def __init__(self, parent, select):
        super().__init__(parent, width=226, height=278, bg=CARD, highlightthickness=0)
        shell = (113, 18, 149, 20, 172, 40, 178, 72, 174, 127, 181, 189,
                 172, 235, 153, 252, 113, 259, 75, 252, 54, 235, 45, 197,
                 52, 129, 48, 72, 55, 39, 76, 22)
        self.create_polygon(shell, smooth=True, splinesteps=24, fill="#202A37",
                            outline="#53667E", width=2)
        self.create_polygon(106, 22, 79, 22, 56, 39, 52, 73, 56, 109, 104, 119,
                            105, 82, fill=FIELD, outline="#53667E")
        self.create_polygon(120, 22, 147, 22, 169, 39, 174, 73, 170, 109, 122, 119,
                            121, 82, fill=FIELD, outline="#53667E")
        self.create_rectangle(106, 49, 120, 88, fill=HOVER, outline=MUTED)
        for y in range(56, 86, 5):
            self.create_line(108, y, 118, y, fill=CARD)
        for y, symbol in ((108, "+"), (133, "−")):
            self.create_rectangle(103, y - 8, 123, y + 8, fill=FIELD, outline="#53667E")
            self.create_text(113, y, text=symbol, fill=MUTED, font=("Segoe UI", 10))
        for coords in ((48, 94, 61, 117), (46, 127, 57, 149), (46, 156, 57, 178)):
            self.create_rectangle(coords, fill=FIELD, outline="#53667E")
        self.create_text(113, 191, text="G5", fill="#6A7D95", font=("Segoe UI", 22, "bold"))
        self.create_line(72, 219, 83, 235, 113, 240, 143, 235, 155, 219,
                         smooth=True, fill="#344d67", width=2)

        callouts = ((21, 49, 80, 63), (113, 16, 113, 55), (205, 49, 146, 63),
                    (21, 176, 51, 168), (21, 137, 51, 138), (205, 143, 120, 133),
                    (205, 239, 149, 249), (205, 101, 120, 108), (21, 99, 54, 105))
        self.callouts = []
        for i, (x, y, target_x, target_y) in enumerate(callouts):
            tag = f"button-{i}"
            line = self.create_line(x, y, target_x, target_y, fill="#687D97", width=1,
                                    dash=(3, 3) if i == 6 else (), tags=tag)
            dot = self.create_oval(target_x - 2, target_y - 2, target_x + 2, target_y + 2,
                                  fill="#687D97", outline="", tags=tag)
            circle = self.create_oval(x - 12, y - 12, x + 12, y + 12, fill=CARD,
                                     outline="#687D97", tags=tag)
            number = self.create_text(x, y, text=str(i + 1), fill=TEXT,
                                      font=("Segoe UI", 11, "bold"), tags=tag)
            self.callouts.append((line, dot, circle, number))
            self.tag_bind(tag, "<Button-1>", lambda _, index=i: select(index))
            self.tag_bind(tag, "<Enter>", lambda _: self.configure(cursor="hand2"))
            self.tag_bind(tag, "<Leave>", lambda _: self.configure(cursor=""))

    def highlight(self, index):
        for i, (line, dot, circle, number) in enumerate(self.callouts):
            active = i == index
            accent = MINT if active else "#687D97"
            self.itemconfigure(line, fill=accent, width=2 if active else 1)
            self.itemconfigure(dot, fill=accent)
            self.itemconfigure(circle, fill=MINT if active else CARD, outline=accent)
            self.itemconfigure(number, fill=BG if active else TEXT)


class ButtonDetector(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, width=sum(width for _, _, width in WINDOWS_BUTTONS),
                         height=31, bg=CARD, highlightthickness=0)
        user32 = WinDLL("user32")
        self.key_state = user32.GetAsyncKeyState
        self.key_state.restype = c_short
        self.job = None
        self.until = {}
        self.indicators = {}
        x = 0
        for code, name, width in WINDOWS_BUTTONS:
            box = self.create_rectangle(x + 1, 1, x + width - 6, 29, fill=FIELD, outline="")
            caption = self.create_text(x + (width - 5) / 2, 15, text=name, fill=TEXT,
                                       font=("Segoe UI", 10))
            self.indicators[code] = box, caption
            x += width
        self.bind("<Enter>", self.start)
        self.bind("<Leave>", self.stop)
        self.bind("<Destroy>", self.stop)

    def start(self, _=None):
        if self.job is None:
            self.sample()

    def sample(self):
        now = monotonic()
        for code, (box, caption) in self.indicators.items():
            if self.key_state(code) & 0x8000:
                self.until[code] = now + 0.55
            active = self.until.get(code, 0) > now
            self.itemconfigure(box, fill=MINT if active else FIELD)
            self.itemconfigure(caption, fill=BG if active else TEXT)
        self.job = self.after(15, self.sample)

    def stop(self, event):
        if self.job is not None:
            self.after_cancel(self.job)
            self.job = None
        self.until.clear()
        if event.type != tk.EventType.Destroy:
            for box, caption in self.indicators.values():
                self.itemconfigure(box, fill=FIELD)
                self.itemconfigure(caption, fill=TEXT)


class ButtonPanel(c.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.selected = None
        self.items = []
        self.rows, self.menus, self.hints = [], [], {}
        self.baseline = tuple(byte & 31 for byte in dict(driver.segments(driver.Config()))[7][1:10])

        layout = c.CTkFrame(self, fg_color="transparent")
        layout.pack(fill="both", expand=True, pady=(0, 8))
        self.diagram = MouseDiagram(layout, self.select)
        self.diagram.pack(side="left", padx=(0, 18))
        assignments = c.CTkFrame(layout, fg_color="transparent")
        assignments.pack(side="left", fill="x", expand=True)
        for i, name in enumerate(BUTTON_NAMES):
            row = c.CTkFrame(assignments, fg_color="transparent", corner_radius=7)
            row.pack(fill="x", pady=1)
            caption = c.CTkFrame(row, fg_color="transparent")
            caption.pack(side="left", padx=(8, 4))
            label(caption, f"{i + 1}   {name}", 13, TEXT, True).pack(anchor="w")
            control = menu(row, ["Default"], "Default", lambda _: None, 218)
            control.pack(side="right", padx=3)
            control.bind("<FocusIn>", lambda _, index=i: self.select(index, focus=False))
            control.bind("<Return>", lambda _, widget=control: widget._clicked())
            control.bind("<space>", lambda _, widget=control: widget._clicked())
            tk.Misc.bind(row, "<Enter>", lambda _, index=i: self.hover(index))
            tk.Misc.bind(row, "<Leave>", lambda _, widget=row: self.leave(widget))
            self.rows.append(row)
            self.menus.append(control)

        test = c.CTkFrame(self, fg_color="transparent")
        test.pack(fill="x", pady=(3, 6))
        label(test, "Identify button", 14, TEXT, True).pack(side="left", padx=(0, 10))
        self.detector = ButtonDetector(test)
        self.detector.pack(side="left")

        footer = c.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", pady=(8, 0))
        button(footer, "Undo reset" if app.reset_backup else "Reset profile", app.reset, 126).pack(side="left")
        self.fix_btn = button(footer, "Fix side buttons", app.fix_sides, 134)
        self.fix_btn.pack(side="left", padx=(8, 0))
        self.sides = button(footer, "", self.toggle_sides, 185)
        self.sides.pack(side="left", padx=8)
        self.sync_sides()
        label(footer, "Native sides need no app.", 13, MUTED).pack(side="right")
        self.notice = label(self, "", 13, MUTED, wraplength=650, justify="left", height=24)
        self.notice.pack(fill="x")
        try:
            self.items = macros.load()
        except (OSError, ValueError) as error:
            self.report(f"Could not load macros.json. {error}", True)
        self.refresh()

    def report(self, message, error=False):
        self.notice.configure(text=message, text_color=WARN if error else MUTED)

    def sync_sides(self):
        active = self.app.pid == driver.ALT_PID
        state = self.app.sides.state if self.app.sides.enabled else "Off"
        self.sides.configure(text=f"Back / Forward · {state}" if active else "Native Back / Forward",
                             state="normal" if active else "disabled",
                             fg_color="#344d67" if active and state == "On" else FIELD)
        self.fix_btn.configure(state="normal" if active and self.app.online and not self.app.pending else "disabled")

    def toggle_sides(self):
        sides = self.app.sides
        sides.enabled = not sides.enabled
        sides.update(self.app.pid)
        self.sync_sides()
        self.report("Keep G5Wired running for Windows Back and Forward. No Apply needed."
                    if sides.enabled else "Side click translation off until re-enabled or restarted.")

    def select(self, index, focus=True):
        self.selected = index
        if self.app.pid == driver.ALT_PID:
            self.app.note.configure(text=BUTTON_NAMES[index], text_color=MUTED)
        self.hover(None)
        if focus:
            self.menus[index].focus_set()

    def hover(self, index):
        active = self.selected if index is None else index
        self.diagram.highlight(active)
        hint = self.hints.get(active, "")
        if hint:
            self.report(hint)
        elif self.notice.cget("text") in self.hints.values():
            self.report(self.default_hint())
        for i, row in enumerate(self.rows):
            row.configure(fg_color="#344d67" if i == active else "transparent")

    def leave(self, row):
        x, y = row.winfo_pointerxy()
        if not (0 <= x - row.winfo_rootx() < row.winfo_width() and
                0 <= y - row.winfo_rooty() < row.winfo_height()):
            self.hover(None)

    def default_hint(self):
        return next(iter(self.hints.values()), "Point to a button on the diagram to find its assignment.")

    def refresh(self):
        old = self.default_hint()
        self.hints.clear()
        bindings = {item["trigger"]: item["name"] for item in self.items if item["trigger"]}
        for i, action in enumerate(self.app.cfg.buttons):
            base = ACTIONS.get(self.baseline[i], "Special")
            if self.app.pid == driver.ALT_PID and i in (3, 4):
                base = ACTIONS[4 if i == 3 else 5]
            names = {None: f"Default · {base}", **ACTIONS}
            for code in range(29):
                names.setdefault(code, f"Base ID {code}")
            choices = {name: code for code, name in names.items()}
            value = names[action]
            if i in MACRO_BUTTONS:
                code, trigger = MACRO_BUTTONS[i]
                macro_names = {f"Macro · {item['name']}": item["name"] for item in self.items}
                bound = bindings.get(trigger)
                if bound:
                    macro_names[REMOVE_MACRO] = ""
                    effective = ((4 if i == 3 else 5) if (action is None and self.app.pid == driver.ALT_PID and i in (3, 4))
                                 else (self.baseline[i] if action is None else action))
                    if effective == code:
                        value = f"Macro · {bound}"
                    elif i != 8:
                        shortcut = ACTIONS[code]
                        short = bound.split(" · ")[0][:32]
                        self.hints[i] = f"{BUTTON_NAMES[i]} is set to {value}. The {short} macro starts on {shortcut}."
                choices = {**macro_names, **choices}
            self.menus[i].configure(values=list(choices), command=lambda name, index=i, values=choices:
                                    self.assign(index, values[name]))
            display = value
            if value.startswith("Macro · ") and len(value) > 26:
                display = value[:23].rstrip(" ·") + "…"
            self.menus[i].set(display)
        if self.notice.cget("text") in ("", old):
            self.report(self.default_hint())

    def assign(self, index, choice):
        self.select(index)
        if isinstance(choice, str):
            self.assign_macro(index, choice)
        else:
            self.app.slot("buttons", index, choice)
            if not self.winfo_exists():
                return
            self.report("")
        self.refresh()

    def assign_macro(self, index, name):
        code, trigger = MACRO_BUTTONS[index]
        try:
            items = macros.load()
            if name and not any(item["name"] == name for item in items):
                raise ValueError("This macro is no longer in the library.")
            replaced = next((item["name"] for item in items
                             if item["trigger"] == trigger and item["name"] != name), None)
            for item in items:
                if item["name"] == name:
                    item["trigger"] = trigger
                elif item["trigger"] == trigger:
                    item["trigger"] = ""
            self.items = self.app.save_button_macros(items, index, code if name else None)
        except (OSError, ValueError) as error:
            self.report(str(error), True)
            return
        if not name:
            self.report(f"Macro binding removed from {BUTTON_NAMES[index]}.")
            return
        message = f"Assigned to {BUTTON_NAMES[index]}."
        if replaced:
            message += f" {replaced} was unbound."
        self.report(message)
