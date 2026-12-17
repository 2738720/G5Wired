"""CustomTkinter library and sequence editor for local macros."""
import tkinter as tk
from tkinter import messagebox

import customtkinter as c

import macros
from theme import BG, FIELD, MINT, MUTED, TEXT, WARN, button, label, menu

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

        header = self.row()
        label(header, "Macro Manager", 20, TEXT, True).pack(side="left")
        button(header, "Minimize to system tray", minimize, 190).pack(side="right")
        listener = self.row((0, 2))
        self.switch = c.CTkSwitch(listener, text="Background listener   OFF", command=self.toggle,
                                  fg_color=FIELD, progress_color="#26665D", button_color=MINT,
                                  button_hover_color="#86F4D2", text_color=TEXT,
                                  font=("Segoe UI", 14, "bold"))
        self.switch.pack(side="left", padx=(0, 14))
        label(listener, "Triggers also keep their normal Windows action.", 13, MUTED).pack(side="left")

        library = self.row((8, 4))
        self.library = menu(library, ["Select macro"], "Select macro", self.select, 290)
        self.library.pack(side="left", padx=(0, 10))
        for title, callback in (("New", self.new), ("Duplicate", self.duplicate), ("Delete", self.delete)):
            button(library, title, callback, 84).pack(side="left", padx=(0, 6))

        settings = self.row()
        self.name = self.field(settings, "Name", 245)
        modes = c.CTkFrame(settings, fg_color="transparent")
        modes.pack(side="left", padx=(0, 12))
        label(modes, "Trigger mode", 13, MUTED).pack(anchor="w")
        self.mode = menu(modes, macros.MODES, macros.MODES[0], lambda _: None, 150)
        self.mode.pack(anchor="w")
        bindings = c.CTkFrame(settings, fg_color="transparent")
        bindings.pack(side="left")
        label(bindings, "Trigger", 13, MUTED).pack(anchor="w")
        self.trigger = menu(bindings, macros.TRIGGERS, "Unbound", self.show_hotkey, 172)
        self.trigger.pack(anchor="w")
        self.hotkey_row = self.row()
        self.hotkey = self.field(self.hotkey_row, "Keyboard hotkey (e.g. Ctrl+Shift+F8)", 245)

        sequence = self.sequence_row = self.row((8, 2))
        label(sequence, "Sequence", 16, TEXT, True).pack(side="left")
        for title, callback in (("Remove", self.remove), ("↓", lambda: self.move(1)),
                                ("↑", lambda: self.move(-1))):
            button(sequence, title, callback, 30 if len(title) == 1 else 82).pack(side="right", padx=(6, 0))
        listing = self.row((0, 4))
        self.steps_list = tk.Listbox(listing, height=5, bg=BG, fg=TEXT, selectbackground="#26665D",
                                     selectforeground=TEXT, font=("Segoe UI", 12), relief="flat",
                                     highlightthickness=0, exportselection=False, activestyle="none")
        self.steps_list.pack(side="left", fill="x", expand=True, ipady=3)
        scroll = c.CTkScrollbar(listing, command=self.steps_list.yview, button_color=FIELD)
        scroll.pack(side="right", fill="y", padx=(4, 0))
        self.steps_list.configure(yscrollcommand=scroll.set)
        self.steps_list.bind("<<ListboxSelect>>", self.select_step)
        # The sequence has its own scrollbar inside the app's scrolling panel.
        self.steps_list.bind("<MouseWheel>", self.scroll_steps)

        editor = self.row((0, 3))
        self.action = menu(editor, macros.STEP_TYPES, "Key combo", self.change_action, 145)
        self.action.pack(side="left", padx=(0, 8))
        self.value = c.CTkEntry(editor, width=175, fg_color=FIELD, border_width=0, text_color=TEXT)
        self.value.pack(side="left", padx=(0, 8))
        self.mouse = menu(editor, macros.MOUSE_BUTTONS, "left", lambda _: None, 175)
        self.add_button = button(editor, "Add step", lambda: self.edit_step(False), 90)
        self.add_button.pack(side="left", padx=(0, 6))
        button(editor, "Update step", lambda: self.edit_step(True), 105).pack(side="left")

        controls = self.row((8, 0))
        button(controls, "Save macro", self.save, 112, True).pack(side="left", padx=(0, 8))
        button(controls, "Dry run", self.dry_run, 92).pack(side="left", padx=(0, 8))
        button(controls, "Test in 3 sec", self.test, 108).pack(side="left", padx=(0, 8))
        button(controls, "Stop playback", self.stop, 124).pack(side="left")
        self.notice = label(self, "", 13, MUTED, wraplength=610, justify="left")
        self.notice.pack(fill="x", pady=(4, 0))
        self.open_item(0 if self.items else None)

    def row(self, pady=3):
        row = c.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", pady=pady)
        return row

    @staticmethod
    def field(parent, name, width):
        box = c.CTkFrame(parent, fg_color="transparent")
        box.pack(side="left", padx=(0, 12))
        label(box, name, 13, MUTED).pack(anchor="w")
        entry = c.CTkEntry(box, width=width, fg_color=FIELD, border_width=0, text_color=TEXT,
                           height=32, font=("Segoe UI", 14))
        entry.pack()
        return entry

    @staticmethod
    def set_entry(entry, value):
        entry.delete(0, "end")
        entry.insert(0, str(value))

    def report(self, text, error=False):
        if hasattr(self, "notice"):
            self.notice.configure(text=text, text_color=WARN if error else MUTED)

    def show_hotkey(self, selection):
        if selection == "Keyboard hotkey":
            self.hotkey_row.pack(fill="x", pady=3, before=self.sequence_row)
        else:
            self.hotkey_row.pack_forget()

    def toggle(self):
        try:
            if self.switch.get():
                self.runtime.enable()
                self.report("Listener on. Saved bindings are active.")
            else:
                self.runtime.disable()
                self.report("Listener off. Playback stopped.")
        except Exception as error:
            self.report(f"Could not start the listener. {error}", True)
        self.sync_switch()

    def sync_switch(self):
        if hasattr(self, "switch"):
            if self.runtime.enabled:
                self.switch.select()
            else:
                self.switch.deselect()
            self.switch.configure(text=f"Background listener   {'ON' if self.runtime.enabled else 'OFF'}")

    def draft(self):
        trigger = macros.TRIGGERS[self.trigger.get()]
        if trigger is None:
            trigger = "keyboard:" + self.hotkey.get()
        return {"name": self.name.get(), "mode": self.mode.get(), "trigger": trigger,
                "steps": list(self.steps)}

    def may_discard(self):
        return self.draft() == self.original or messagebox.askokcancel(
            "Discard edits?", "Leave this macro without saving its edits?", parent=self.winfo_toplevel())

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
        self.report("Save the copy to add it to the library.")

    def delete(self):
        if self.index is None:
            if self.may_discard():
                self.open_item(0 if self.items else None)
            return
        if messagebox.askyesno("Delete macro?", f"Delete {self.library_name()} from the library?",
                               parent=self.winfo_toplevel()):
            items = self.items[:self.index] + self.items[self.index + 1:]
            self.commit(items, min(self.index, len(items) - 1) if items else None, "Macro deleted.")

    def refresh_library(self):
        names = [item["name"] for item in self.items]
        self.library.configure(values=names or ["No saved macros"], state="normal" if names else "disabled",
                               command=self.select)
        self.library.set(self.library_name())

    def set_trigger(self, trigger):
        kind = "Keyboard hotkey" if trigger.startswith("keyboard:") else next(
            name for name, value in macros.TRIGGERS.items() if value == trigger)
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
        for step in self.steps:
            self.steps_list.insert("end", f"  {STEP_LABELS[step['action']]}   ·   {step['value']}")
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
        self.report(message)

    def dry_run(self):
        try:
            steps = macros.validate_sequence(self.steps)
        except ValueError as error:
            self.report(str(error), True)
            return
        delay = sum(step["value"] for step in steps if step["action"] in ("delay", "hold_left"))
        self.report(f"Dry run passed · {len(steps)} steps · {delay:,} ms in holds and delays · No input sent.")

    def test(self):
        try:
            item = {"name": self.name.get().strip() or "macro", "steps": macros.validate_sequence(self.steps)}
            started = self.runtime.start(item, test=True)
        except Exception as error:
            self.report(str(error), True)
            return
        self.report("Test starts in 3 seconds. Focus the target window now." if started else
                    "Stop the current playback before testing.", not started)

    def stop(self):
        self.runtime.stop()
        self.report("Playback stop requested.")
