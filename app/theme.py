"""Shared Fluent-inspired dark surfaces and controls."""
import customtkinter as c

BG, CARD, FIELD, HOVER = "#1c1e24", "#282b32", "#363941", "#444851"
TEXT, MUTED, MINT, WARN = "#f6f7fb", "#b2b6c1", "#94caff", "#ffacba"
RAIL, LINE, SELECT = "#191c23", "#3b3e47", "#304760"


def label(parent, text, size=14, color=TEXT, bold=False, **kw):
    kw.setdefault("height", size+8)
    return c.CTkLabel(parent, text=text, text_color=color, anchor="w",
                      font=("Segoe UI Semibold" if bold else "Segoe UI", size), **kw)


def button(parent, text, command, width=110, primary=False):
    return c.CTkButton(parent, text=text, width=width, height=33, corner_radius=6,
                       font=("Segoe UI Semibold" if primary else "Segoe UI", 14), command=command,
                       border_width=0 if primary else 1, border_color=HOVER,
                       text_color="#102034" if primary else TEXT, fg_color=MINT if primary else FIELD,
                       hover_color="#b4dcff" if primary else HOVER)


def menu(parent, choices, value, callback, width=150):
    choices = list(choices)
    names = [str(v) for v in choices]
    control = c.CTkOptionMenu(parent, values=names, width=width, height=32, corner_radius=6,
        dynamic_resizing=False, fg_color=FIELD, button_color=FIELD, button_hover_color=HOVER,
        dropdown_fg_color=FIELD, dropdown_hover_color=HOVER, text_color=TEXT,
        dropdown_font=("Segoe UI", 14), font=("Segoe UI", 14), command=lambda name: callback(choices[names.index(name)]))
    control.set(str(value))
    return control


class Navigation(c.CTkFrame):
    def __init__(self, parent, tabs, command):
        super().__init__(parent, fg_color="transparent")
        self.controls = {}
        for index, (name, icon) in enumerate(zip(tabs, (0xe9d9, 0xe790, 0xe962, 0xe9d2, 0xe765, 0xe7fc))):
            if index == 3:
                c.CTkFrame(self, fg_color=LINE, height=1).pack(fill="x", padx=10, pady=12)
            entry = c.CTkFrame(self, corner_radius=6, height=42, fg_color=RAIL)
            entry.pack(fill="x", pady=2)
            entry.pack_propagate(False)
            marker = c.CTkFrame(entry, width=3, height=19, corner_radius=2)
            marker.pack(side="left")
            glyph = c.CTkLabel(entry, text=chr(icon), font=("Segoe MDL2 Assets", 17), text_color=TEXT, width=24)
            glyph.pack(side="left", padx=(11, 10))
            caption = label(entry, name, 14)
            caption.pack(side="left")
            self.controls[name] = (entry, marker, glyph, caption)
            for widget in self.controls[name]:
                widget.bind("<Button-1>", lambda _, n=name: self.activate(n, command))
                widget.bind("<Enter>", lambda _, n=name: self.paint(n, True))
                widget.bind("<Leave>", lambda _, n=name: self.paint(n))

    def paint(self, name, hover=False):
        entry, marker, glyph, caption = self.controls[name]
        chosen = self.current == name
        bg = "#30353f" if chosen else "#252933" if hover else RAIL
        entry.configure(fg_color=bg)
        marker.configure(fg_color=MINT if chosen else bg)
        glyph.configure(text_color=MINT if chosen else MUTED)
        caption.configure(text_color=TEXT if chosen or hover else "#d6dae4")

    def activate(self, name, command):
        if name != self.current:
            self.set(name)
            command(name)

    def set(self, name):
        self.current = name
        for item in self.controls:
            self.paint(item)

    def get(self):
        return self.current
