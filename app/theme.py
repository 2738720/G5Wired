"""Shared desktop controls and colors."""
import customtkinter as c

BG, CARD, FIELD, HOVER = "#101319", "#191F29", "#283241", "#37475C"
TEXT, MUTED, MINT, WARN = "#F1F5FA", "#ADBBCF", "#61E2BD", "#FFBA87"


def label(parent, text, size=14, color=TEXT, bold=False, **kw):
    return c.CTkLabel(parent, text=text, text_color=color, anchor="w",
                      font=("Segoe UI", size, "bold" if bold else "normal"), **kw)


def button(parent, text, command, width=110, primary=False):
    return c.CTkButton(parent, text=text, width=width, height=36, corner_radius=9,
                       font=("Segoe UI", 14, "bold"), command=command,
                       text_color=BG if primary else TEXT, fg_color=MINT if primary else FIELD,
                       hover_color="#86F4D2" if primary else HOVER)


def menu(parent, choices, value, callback, width=150):
    choices = list(choices)
    names = [str(v) for v in choices]
    control = c.CTkOptionMenu(parent, values=names, width=width, height=32,
        dynamic_resizing=False, fg_color=FIELD, button_color=HOVER, button_hover_color="#435773",
        dropdown_fg_color=FIELD, dropdown_hover_color=HOVER, text_color=TEXT,
        font=("Segoe UI", 14), command=lambda name: callback(choices[names.index(name)]))
    control.set(str(value))
    return control
