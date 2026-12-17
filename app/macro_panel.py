"""CustomTkinter library and sequence editor for local macros."""
import tkinter as tk


import customtkinter as c

import macros
from theme import BG, FIELD, MINT, MUTED, TEXT, WARN, button, label, menu

SHORTCUTS = {"No shortcut": "", "Keyboard hotkey": None, "Back button": "x1",
             "Forward button": "x2", "Middle click": "middle", **macros.SWIPES}
STEP_HELP = {
    "Key combo": "Tap a key or combination, such as A or Ctrl+C. Keys release automatically.",
    "Key press": "Hold a key down. Add a matching Key release step later.",
    "Key release": "Release a key held by an earlier Key press step.",
    "Mouse click": "Choose which mouse button to click once.",
    "Hold left (ms)": "Hold the left button for this many milliseconds, then release it.",
    "Delay (ms)": "Pause before the next step. 1,000 milliseconds equals one second.",
}
STEP_LABELS = {action: name for name, action in macros.STEP_TYPES.items()}


class MacroPanel(c.CTkFrame):
    def __init__(self, parent, runtime, minimize):
        super().__init__(parent, fg_color="transparent")
        self.runtime = runtime
        try:
            self.items = macros.load()
        except (OSError, ValueError) as error:
            label(self, "Could not load macros.json", 20, WARN, True).pack(anchor="w")
            label(self, str(error), 14, MUTED, wraplength=620).pack(anchor="w")
            label(self, "Repair the library file and restart the app.", 14, MUTED).pack(anchor="w")
            return
        runtime.set_library(self.items)

        heading = self.row((0,0))
        label(heading, "Saved macros", 16, TEXT, True).pack(side="left")
        self.undo_button = button(heading, "Undo delete", self.undo_delete, 110)
        self.deleted = None
        self.discard = None

        library = self.row((8, 4))
        self.library = menu(library, ["Select macro"], "Select macro", self.select, 290)
        self.library.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.explain(self.library, "Open a saved macro to edit its shortcut and steps.")
        for title, callback, hint in (
                ("New macro", self.new, "Start a blank macro. Save it to add it to your library."),
                ("Make a copy", self.duplicate, "Copy the steps into a new draft without the shortcut."),
                ("Delete macro", self.delete, "Delete the selected macro. Undo delete restores the last one.")):
            self.explain(button(library, title, callback, 100), hint).pack(side="left", padx=(0, 5))

        settings = self.row()
        self.name = self.field(settings, "Macro name", 215)
        self.explain(self.name, "The name shown in your saved macros and the Buttons menu.")
        modes = c.CTkFrame(settings, fg_color="transparent")
        modes.pack(side="left", padx=(0, 12))
        label(modes, "How it runs", 13, MUTED).pack(anchor="w")
        self.mode = menu(modes, macros.MODES, macros.MODES[0], self.explain_mode, 150)
        self.mode.pack(anchor="w")
        self.explain(self.mode, "Press once runs one time. Hold to repeat stops on release. Toggle stops on the next press.")
        bindings = c.CTkFrame(settings, fg_color="transparent")
        bindings.pack(side="left")
        label(bindings, "Start with", 13, MUTED).pack(anchor="w")
        self.trigger = menu(bindings, SHORTCUTS, "No shortcut", self.show_hotkey, 180)
        self.trigger.pack(anchor="w")
        self.explain(self.trigger, "Choose a mouse button, swipe or keyboard shortcut. No shortcut means manual runs only.")
        self.hotkey_row = self.row()
        self.hotkey = self.field(self.hotkey_row, "Keyboard shortcut", 245)

        self.explain(self.hotkey, "Type a shortcut such as Ctrl+Shift+F8. Save it, then enable Macro shortcuts.")
        sequence = self.sequence_row = self.row((8, 2))
        label(sequence, "Steps", 16, TEXT, True).pack(side="left")
        for title, callback, hint in (
                ("Remove step", self.remove, "Remove only the selected step from this draft."),
                ("Move down", lambda: self.move(1), "Run the selected step one position later."),
                ("Move up", lambda: self.move(-1), "Run the selected step one position earlier.")):
            self.explain(button(sequence, title, callback, 104), hint).pack(side="right", padx=(6, 0))
        listing = self.row((0, 4))
        self.steps_list = tk.Listbox(listing, height=4, bg=BG, fg=TEXT, selectbackground="#344d67",
                                     selectforeground=TEXT, font=("Segoe UI", -14), relief="flat",
                                     highlightthickness=0, exportselection=False, activestyle="none")
        listing.pack_configure(fill="both", expand=True)
        self.steps_list.pack(side="left", fill="both", expand=True, ipady=3)
        scroll = c.CTkScrollbar(listing, height=48, command=self.steps_list.yview, button_color=FIELD)
        scroll.pack(side="right", fill="y", padx=(4, 0))
        self.steps_list.configure(yscrollcommand=scroll.set)
        self.steps_list.bind("<<ListboxSelect>>", self.select_step)
        self.steps_list.bind("<MouseWheel>", self.scroll_steps)
        self.explain(self.steps_list, "Steps run from top to bottom. Select one to edit, move or remove it.")

        editor = self.row((0, 3))
        self.action = menu(editor, macros.STEP_TYPES, "Key combo", self.change_action, 145)
        self.action.pack(side="left", padx=(0, 8))
        self.value = c.CTkEntry(editor, width=175, fg_color=FIELD, border_width=0, text_color=TEXT)
        self.value.pack(side="left", padx=(0, 8))
        self.mouse = menu(editor, macros.MOUSE_BUTTONS, "left", lambda _: None, 175)
        for control in (self.action, self.value, self.mouse):
            self.explain(control, lambda: STEP_HELP.get(self.action.get(), "Choose a step type."))
        self.add_button = button(editor, "Add to end", lambda: self.edit_step(False), 105)
        self.explain(self.add_button, "Add this action after the last step.")
        self.add_button.pack(side="left", padx=(0, 6))
        self.explain(button(editor, "Replace selected", lambda: self.edit_step(True), 142),
                     "Replace the selected step with the action and value on this row.").pack(side="left")

        controls = self.row((8, 0))
        for title, callback, width, hint in (
                ("Save macro", self.save, 110, "Save the steps and shortcut on this PC. No mouse write is needed."),
                ("Check steps", self.dry_run, 115, "Check for errors without sending any keys or clicks."),
                ("Run once in 3 sec", self.test, 152, "Sends real input once after three seconds, even with Macro shortcuts off."),
                ("Stop playback", self.stop, 125, "Cancel the countdown or running macro. Saved shortcuts stay enabled.")):
            self.explain(button(controls, title, callback, width, callback == self.save), hint).pack(
                side="left", padx=(0, 8))
        self.help = label(self, "Hover over a control for help.", 13, MINT, wraplength=650, justify="left")
        self.help.pack(fill="x", pady=(6,0))
        self.notice = label(self, "", 13, MUTED, wraplength=610, justify="left")
        self.notice.pack(fill="x", pady=(4, 0))
        self.open_item(0 if self.items else None)

    def explain(self, widget, hint):
        def show(_):
            self.help.configure(text=hint() if callable(hint) else hint)
        def clear(_):
            self.help.configure(text="Hover over a control for help.")
        for event, callback in (("<Enter>", show), ("<Leave>", clear),
                                ("<FocusIn>", show), ("<FocusOut>", clear)):
            widget.bind(event, callback, add="+")
        return widget

    def row(self, pady=3):
        row = c.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", pady=pady)
        return row

    @staticmethod
    def field(parent, name, width):
        box = c.CTkFrame(parent, fg_color="transparent")
        box.pack(side="left", fill="x", expand=True, padx=(0, 12))
        label(box, name, 13, MUTED).pack(anchor="w")
        entry = c.CTkEntry(box, width=width, fg_color=FIELD, border_width=0, text_color=TEXT,
                           height=32, font=("Segoe UI", 14))
        entry.pack(fill="x")
        return entry

    @staticmethod
    def set_entry(entry, value):
        entry.delete(0, "end")
        entry.insert(0, str(value))

    def report(self, text, error=False):
        if hasattr(self, "notice"):
            self.notice.configure(text=text, text_color=WARN if error else MUTED)

    def explain_mode(self, mode):
        self.report({"Press once": "Run the steps once per press.",
                     "Hold to repeat": "Repeat while held. Releasing stops playback immediately.",
                     "Toggle": "Press once to start repeating. Press again to stop."}[mode])

    def show_hotkey(self, selection):
        if selection in macros.SWIPES:
            self.report("Hold middle click, move at least 80 pixels in that direction and release.")
            self.mode.set("Press once")
        elif selection == "No shortcut":
            self.report("Manual playback only. Use Run once in 3 sec to try it.")
        else:
            self.report("Save this macro and turn on Macro shortcuts to use it.")
        self.mode.configure(state="disabled" if selection in macros.SWIPES else "normal")
        if selection == "Keyboard hotkey":
            self.hotkey_row.pack(fill="x", pady=3, before=self.sequence_row)
        else:
            self.hotkey_row.pack_forget()

    def draft(self):
        trigger = SHORTCUTS[self.trigger.get()]
        if trigger is None:
            trigger = "keyboard:" + self.hotkey.get()
        return {"name": self.name.get(), "mode": self.mode.get(), "trigger": trigger,
                "steps": list(self.steps)}

    def may_discard(self):
        draft = self.draft()
        if draft == self.original or self.discard == draft:
            self.discard = None
            return True
        self.discard = draft
        self.report("Unsaved changes. Repeat to discard or save the macro.")
        return False

    def select(self, name):
        if self.may_discard():
            self.open_item(next(i for i, item in enumerate(self.items) if item["name"] == name))
        else:
            self.library.set(self.library_name())

    def library_name(self):
        return self.items[self.index]["name"] if self.index is not None else "Unsaved macro"

    def unique_name(self, base):
        used = {item["name"].casefold() for item in self.items}
        name, i = base[:80], 2
        while name.casefold() in used:
            suffix = f" {i}"
            name = base[:80 - len(suffix)] + suffix
            i += 1
        return name

    def new(self):
        if self.may_discard():
            self.open_item(None)
            self.name.focus_set()

    def duplicate(self):
        draft = self.draft()
        draft.update(name=self.unique_name((draft["name"].strip() or "Macro")[:75] + " copy"), trigger="")
        self.open_item(None, draft)
        self.report("Unsaved copy")

    def delete(self):
        if self.index is None:
            if self.may_discard():
                self.open_item(0 if self.items else None)
            return
        index, item = self.index, self.items[self.index]
        items = self.items[:index] + self.items[index+1:]
        if self.commit(items, min(index, len(items)-1) if items else None, "Deleted"):
            self.deleted = (index, item)
            self.undo_button.pack(side="right")

    def undo_delete(self):
        if not self.may_discard():
            return
        index, item = self.deleted
        items = self.items.copy()
        items.insert(index, item)
        if self.commit(items, index, "Restored"):
            self.deleted = None
            self.undo_button.pack_forget()

    def refresh_library(self):
        names = [item["name"] for item in self.items]
        self.library.configure(values=names or ["No saved macros"], state="normal" if names else "disabled",
                               command=self.select)
        self.library.set(self.library_name())

    def set_trigger(self, trigger):
        kind = "Keyboard hotkey" if trigger.startswith("keyboard:") else next(
            name for name, value in SHORTCUTS.items() if value == trigger)
        self.trigger.set(kind)
        self.set_entry(self.hotkey, trigger.removeprefix("keyboard:") if kind == "Keyboard hotkey" else "")
        self.show_hotkey(kind)

    def sync_triggers(self, items):
        if not hasattr(self, "library"):
            return
        name = self.library_name() if self.index is not None else None
        self.items = items
        self.index = next((i for i, item in enumerate(items) if item["name"] == name), None)
        if self.index is not None:
            trigger = items[self.index]["trigger"]
            if self.draft()["trigger"] == self.original["trigger"]:
                self.set_trigger(trigger)
            self.original = {**self.original, "trigger": trigger}
        self.refresh_library()

    def open_item(self, index, draft=None):
        self.index = index
        if draft is None:
            draft = self.items[index] if index is not None else {
                "name": self.unique_name("New macro"), "mode": macros.MODES[0], "trigger": "", "steps": []}
        self.discard = None
        self.original = draft
        self.refresh_library()
        self.set_entry(self.name, draft["name"])
        self.mode.set(draft["mode"])
        self.set_trigger(draft["trigger"])
        self.steps = list(draft["steps"])
        self.action.set("Key combo")
        self.change_action("Key combo")
        self.refresh_steps()
        self.report("")

    def scroll_steps(self, event):
        self.steps_list.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    def change_action(self, name):
        self.value.pack_forget()
        self.mouse.pack_forget()
        if name == "Mouse click":
            self.mouse.pack(side="left", padx=(0, 8), before=self.add_button)
        else:
            self.value.delete(0, "end")
            self.value.configure(placeholder_text={"Key combo": "e.g. Win+Left", "Delay (ms)": "e.g. 250",
                                                   "Hold left (ms)": "e.g. 150"}
                                 .get(name, "e.g. Ctrl"))
            self.value.pack(side="left", padx=(0, 8), before=self.add_button)

    def select_step(self, _=None):
        selection = self.steps_list.curselection()
        if selection:
            step = self.steps[selection[0]]
            name = STEP_LABELS[step["action"]]
            self.action.set(name)
            self.change_action(name)
            if name == "Mouse click":
                self.mouse.set(step["value"])
            else:
                self.set_entry(self.value, step["value"])

    def refresh_steps(self, index=None):
        self.steps_list.delete(0, "end")
        for number, step in enumerate(self.steps, 1):
            value = str(step["value"]).replace("_", " ")
            if step["action"] in ("delay","hold_left"):
                value += " ms"
            action = STEP_LABELS[step["action"]].replace(" (ms)", "")
            self.steps_list.insert("end", f"  {number:02}     {action}      {value}")
        if index is not None:
            self.steps_list.selection_set(index)
            self.steps_list.see(index)
            self.select_step()

    def edit_step(self, update):
        selection = self.steps_list.curselection()
        if update and not selection:
            self.report("Select the step to update.", True)
            return
        action = macros.STEP_TYPES[self.action.get()]
        value = self.mouse.get() if action == "click" else self.value.get().strip()
        if action in ("delay", "hold_left") and value.isascii() and value.isdecimal() and len(value) <= 6:
            value = int(value)
        try:
            step = macros.validate_step({"action": action, "value": value})
        except ValueError as error:
            self.report(str(error), True)
            return
        index = selection[0] if update else len(self.steps)
        self.steps[index:index + int(update)] = [step]
        self.refresh_steps(index)
        self.report("Unsaved sequence edits.")

    def remove(self):
        selection = self.steps_list.curselection()
        if selection:
            index = selection[0]
            del self.steps[index]
            self.refresh_steps(min(index, len(self.steps) - 1) if self.steps else None)
            self.report("Unsaved sequence edits.")

    def move(self, offset):
        selection = self.steps_list.curselection()
        if selection and 0 <= selection[0] + offset < len(self.steps):
            index, other = selection[0], selection[0] + offset
            self.steps[index], self.steps[other] = self.steps[other], self.steps[index]
            self.refresh_steps(other)
            self.report("Unsaved sequence edits.")

    def save(self):
        items = list(self.items)
        index = self.index if self.index is not None else len(items)
        items[index:index + (self.index is not None)] = [self.draft()]
        self.commit(items, index, "Saved locally.")

    def commit(self, items, index, message):
        try:
            saved = macros.save(items)
        except (OSError, ValueError) as error:
            self.report(str(error), True)
            return
        self.items = saved
        self.runtime.set_library(saved)
        self.open_item(index)
        if self.draft()["trigger"] and not self.runtime.enabled:
            message += " Enable Macro shortcuts in the sidebar to use it."
        self.report(message)
        return True

    def dry_run(self):
        try:
            steps = macros.validate_sequence(self.steps)
        except ValueError as error:
            self.report(str(error), True)
            return
        delay = sum(step["value"] for step in steps if step["action"] in ("delay", "hold_left"))
        self.report(f"Steps valid · {len(steps)} steps · {delay:,} ms in holds and delays · No input sent.")

    def test(self):
        if self.runtime.pause_reason:
            self.report(self.runtime.pause_reason)
            return
        try:
            item = {"name": self.name.get().strip() or "macro", "steps": macros.validate_sequence(self.steps)}
            started = self.runtime.start(item, test=True)
        except Exception as error:
            self.report(str(error), True)
            return
        self.report("Running once in 3 seconds. Switch to the target window." if started else
                    "Stop the current playback before testing.", not started)

    def stop(self):
        self.runtime.stop()
        self.report("Playback stop requested.")
