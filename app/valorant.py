"""Offline timing presets. Sources and assumptions are recorded in README.md."""
import customtkinter as c

from macros import REPEAT_GAP_MS, TRIGGERS
from theme import FIELD, MINT, MUTED, WARN, button, label, menu

# Primary rounds/s, continuous ADS rounds/s, magazine, historical recovery (ms).
# Bulldog and Stinger use native bursts in ADS.
WEAPONS = {
    "Vandal": (9.75, 8.775, 25, 375),
    "Phantom": (11, 9.9, 30, 350),
    "Bulldog": (10, None, 24, 350),
    "Spectre": (13.33, 12, 30, None),
    "Stinger": (16, None, 20, None),
}


def preset(weapon, sight, rounds, pause, mode, trigger):
    primary, ads, _, recovery = WEAPONS[weapon]
    rate = primary if sight == "Hip fire" else ads
    if rate is None:
        raise ValueError("This weapon already fires native bursts in ADS.")
    # Shot one is at t=0. Center the release between shots N and N+1.
    hold = round((rounds - 0.5) * 1000 / rate)
    gap = pause or recovery or 450
    steps = [{"action": "hold_left", "value": hold}]
    if mode == "Hold to repeat":
        steps.append({"action": "delay", "value": gap - REPEAT_GAP_MS})
    item = {"name": f"{weapon} · {sight} · {rounds} rd · {mode}", "mode": mode,
            "trigger": trigger, "steps": steps}
    return item, rate, hold, gap


class ValorantPanel(c.CTkFrame):
    def __init__(self, parent, open_preset, trigger_hint):
        super().__init__(parent, fg_color="transparent")
        self.trigger_hint = trigger_hint
        label(self, "VALORANT   /   Burst timing", 21, bold=True).pack(anchor="w")
        label(self, "Riot prohibits unauthorized automation. Using macros in VALORANT risks a ban.",
              14, WARN, wraplength=610, justify="left").pack(anchor="w", pady=(2, 10))
        self.weapon = c.CTkSegmentedButton(self, values=list(WEAPONS), command=self.update_preview,
            height=38, fg_color=FIELD, unselected_color=FIELD, selected_color="#A33447",
            selected_hover_color="#BF4055", font=("Segoe UI", 14, "bold"))
        self.weapon.pack(fill="x")
        self.weapon.set("Vandal")

        def row():
            frame = c.CTkFrame(self, fg_color="transparent")
            frame.pack(fill="x", pady=(8, 0))
            return frame

        def choice(parent, title, choices, default, width=170):
            field = c.CTkFrame(parent, fg_color="transparent")
            field.pack(side="left", padx=(0, 14))
            label(field, title, 13, MUTED).pack(anchor="w")
            control = menu(field, choices, default, self.update_preview, width)
            control.pack()
            return control

        fire = row()
        self.sight = choice(fire, "Firing mode", ["Hip fire", "ADS"], "Hip fire")
        self.rounds = choice(fire, "Shots per burst", range(1, 7), 3)
        self.pause = choice(fire, "Pause after release (ms)", ["Auto", 350, 375, 400, 450, 500, 600], "Auto")
        controls = row()
        self.mode = choice(controls, "Playback", ["Hold to repeat", "Press once"], "Hold to repeat")
        self.trigger = choice(controls, "Trigger", ["XButton1 / Back", "XButton2 / Forward",
                              "Middle Click", "Unbound"], "XButton1 / Back")
        button(controls, "Open in Macros", lambda: open_preset(self.item), 170, True).pack(
            side="left", anchor="s")
        card = c.CTkFrame(self, fg_color=FIELD)
        card.pack(fill="x", pady=(16, 6))
        self.summary = label(card, "", 17, MINT, True)
        self.summary.pack(anchor="w", padx=15, pady=(8, 0))
        self.detail = label(card, "", 14, justify="left", wraplength=600)
        self.detail.pack(anchor="w", padx=15, pady=(0, 8))
        label(self, "Estimates assume immediate first fire and normal speed. Windows timing, spread and "
              "game input handling can change results. Select 1 for taps. ADS requires aiming manually.",
              13, MUTED, wraplength=620, justify="left").pack(anchor="w")
        self.hint = label(self, "", 13, WARN, wraplength=620, justify="left")
        self.hint.pack(anchor="w", pady=4)
        self.update_preview()

    def update_preview(self, _=None):
        weapon = self.weapon.get()
        _, ads, magazine, recovery = WEAPONS[weapon]
        if not ads:
            self.sight.set("Hip fire")
        self.sight.configure(state="normal" if ads else "disabled")
        repeat = self.mode.get() == "Hold to repeat"
        self.pause.configure(state="normal" if repeat else "disabled")
        pause = None if self.pause.get() == "Auto" else int(self.pause.get())
        count = int(self.rounds.get())
        self.item, rate, hold, gap = preset(weapon, self.sight.get(), count, pause,
                                           self.mode.get(), TRIGGERS[self.trigger.get()])
        timing = f"Hold {hold} ms"
        if repeat:
            timing += f"    /    Rest {gap} ms    /    Cycle {hold + gap} ms"
        self.summary.configure(text=timing)
        details = (f"{rate:g} rounds/s    ·    {1000/rate:.1f} ms apart    ·    "
                   f"{magazine // count} full bursts + {magazine % count} spare rounds")
        if repeat:
            details += "\n" + ("Custom pause" if pause else "Historical recovery used as pause" if recovery
                               else "450 ms estimated pause, no verified recovery value")
        if not ads:
            details += "    ·    Native ADS burst"
        self.detail.configure(text=details)
        self.hint.configure(text=self.trigger_hint(self.item["trigger"]))
