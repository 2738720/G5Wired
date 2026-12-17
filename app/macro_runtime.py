"""Windows software triggers and cancellable input playback. No HID access."""
from queue import Empty, SimpleQueue
from threading import Event, Thread

from macros import KEY_CODES, MODIFIERS, REPEAT_GAP_MS, chord, swipe

VK_NAMES = {code: name for name, code in KEY_CODES.items()}
VK_NAMES.update({0x10: "shift", 0x11: "ctrl", 0x12: "alt", 0xA1: "shift",
                 0xA3: "ctrl", 0xA5: "alt", 0x5C: "win"})
MOUSE_CODES = {0x04: "middle", 0x05: "x1", 0x06: "x2"}
EXTENDED = {"pageup", "pagedown", "end", "home", "left", "up", "right", "down",
            "printscreen", "insert", "delete", "win", "menu", "numlock",
            "volume_mute", "volume_down", "volume_up", "media_next", "media_previous",
            "media_stop", "media_play_pause"}


class WindowsInput:
    def __init__(self):
        from ctypes import WinDLL, byref, c_short, sizeof
        from pynput import keyboard, mouse
        from pynput._util import win32

        self.keyboard, self.mouse, self.win32 = keyboard, mouse, win32
        self.byref, self.sizeof = byref, sizeof
        self.user32 = WinDLL("user32")
        self.user32.GetAsyncKeyState.restype = c_short

    def listen(self, emit):
        def key_event(message, data):
            if not data.flags & 0x12 and data.vkCode in VK_NAMES:
                emit("key", data.vkCode, message in (0x0100, 0x0104))
            return False  # Skip pynput translation. The Windows event still propagates.

        def mouse_event(x, y, button, pressed, injected):
            if not injected and button.name in MOUSE_CODES.values():
                emit("mouse", button.name, pressed, (x, y) if button.name == "middle" else None)

        return (self.keyboard.Listener(win32_event_filter=key_event),
                self.mouse.Listener(on_click=mouse_event))

    def down(self, code):
        return bool(self.user32.GetAsyncKeyState(code) & 0x8000)

    def already_down(self, key):
        return any(self.down(vk) for vk, name in VK_NAMES.items() if name == key)

    def send(self, kind, payload):
        frame = self.win32.INPUT(type=kind, value=payload)
        if self.win32.SendInput(1, self.byref(frame), self.sizeof(frame)) != 1:
            raise OSError("Windows rejected the input. Check the target window's privileges.")

    def key(self, name, pressed):
        vk = KEY_CODES[name]
        flags = int(name in EXTENDED) | (0 if pressed else 2)
        data = self.win32.KEYBDINPUT(wVk=vk, wScan=self.user32.MapVirtualKeyW(vk, 0),
                                     dwFlags=flags)
        self.send(self.win32.INPUT.KEYBOARD, self.win32.INPUT_union(ki=data))

    def mouse_button(self, name, pressed):
        up, down, button = self.mouse.Button[name].value
        data = self.win32.MOUSEINPUT(dwFlags=down if pressed else up, mouseData=button)
        self.send(self.win32.INPUT.MOUSE, self.win32.INPUT_union(mi=data))


class Runtime:
    def __init__(self, backend=WindowsInput):
        self.backend_factory = backend
        self.backend = None
        self.events = SimpleQueue()
        self.session = None
        self.listeners = ()
        self.keys, self.buttons = set(), set()
        self.bindings = {}
        self.active = None
        self.practice = False
        self.pause_reason = ""
        self.requested = False
        self.swipe_start = None

    @property
    def enabled(self):
        return self.session is not None

    def enable(self):
        self.requested = True
        if self.enabled or self.pause_reason:
            return
        backend = self.get_backend()
        session = object()
        self.keys = {vk for vk in VK_NAMES if vk not in (0x10, 0x11, 0x12) and backend.down(vk)}
        self.buttons = {name for vk, name in MOUSE_CODES.items() if backend.down(vk)}
        self.listeners = backend.listen(lambda *event: self.events.put((session, *event)))
        self.session = session
        try:
            for listener in self.listeners:
                listener.start()
        except Exception:
            self.disable()
            raise

    def get_backend(self):
        if self.backend is None:
            self.backend = self.backend_factory()
        return self.backend

    def set_library(self, items):
        self.stop()
        self.swipe_start = None
        self.bindings = {item["trigger"]: item for item in items if item["trigger"]}

    def pause_for(self, reason):
        if self.pause_reason == reason:
            return
        self.pause_reason = reason
        if reason:
            self._disconnect()
        elif self.requested:
            try:
                self.enable()
            except Exception:
                self.disable()
                raise

    def disable(self):
        self.requested = False
        self._disconnect()

    def _disconnect(self):
        self.session = None
        self.swipe_start = None
        self.stop()
        for listener in self.listeners:
            if listener.is_alive():
                listener.stop()
        self.listeners = ()

    def stop(self):
        if self.active:
            self.active["cancel"].set()
            self.active["ready"].set()

    def close(self):
        self.disable()
        if self.active:
            self.active["worker"].join()

    def poll(self):
        if self.enabled and not all(listener.is_alive() for listener in self.listeners):
            self.disable()
            yield "Shortcut detection stopped. Turn on Macro shortcuts to retry."
        # Bound the work done by each GUI tick during sustained input.
        for _ in range(128):
            try:
                session, *event = self.events.get_nowait()
            except Empty:
                break
            if session is self.session and self.enabled:
                self.handle(*event)
        if self.active and not self.active["worker"].is_alive():
            run, self.active = self.active, None
            yield run["status"]

    def handle(self, kind, code, pressed, position=None):
        state = self.keys if kind == "key" else self.buttons
        if pressed == (code in state):
            return  # Ignore auto-repeat and duplicate transitions.
        if pressed:
            state.add(code)
        else:
            state.discard(code)
        if self.practice and kind == "mouse":
            self.swipe_start = None
            if pressed:
                return
        if kind == "mouse" and code == "middle":
            origin, self.swipe_start = self.swipe_start, None
            if self.practice:
                return
            if pressed:
                self.swipe_start = position
            elif origin and position:
                direction = swipe(origin, position)
                shortcut = self.bindings.get(f"swipe:{direction}")
                if shortcut:
                    self.start(shortcut)
        key_names = {VK_NAMES[vk] for vk in self.keys}
        if not pressed:
            if self.active:
                if not self.active["modifiers"] & key_names:
                    self.active["ready"].set()
                if self.active["mode"] == "Hold to repeat":
                    trigger = self.active["trigger"]
                    held = (set(chord(trigger.removeprefix("keyboard:"))) <= key_names
                            if trigger.startswith("keyboard:") else trigger in self.buttons)
                    if not held:
                        self.stop()
            return
        trigger = code
        if kind == "key":
            name = VK_NAMES[code]
            if name in MODIFIERS:
                return
            trigger = "keyboard:" + "+".join([key for key in MODIFIERS if key in key_names] + [name])
        item = self.bindings.get(trigger)
        if item:
            if (self.active and self.active["worker"].is_alive() and self.active["trigger"] == trigger
                    and self.active["mode"] == "Toggle"):
                self.stop()
            else:
                self.start(item)

    def start(self, item, *, test=False):
        if self.pause_reason:
            return False
        if self.active:
            if self.active["worker"].is_alive():
                return False
            self.active = None
        backend = self.get_backend()
        trigger = "" if test else item["trigger"]
        mode = "Press once" if test else item["mode"]
        # Let the user release trigger modifiers before playing a tap or toggle.
        # Otherwise Ctrl+F8 followed by Win+Left, for example, sends Ctrl+Win+Left.
        modifiers = (set(trigger.removeprefix("keyboard:").split("+")) & set(MODIFIERS)
                     if trigger.startswith("keyboard:") and mode != "Hold to repeat" else set())
        run = {"trigger": trigger, "cancel": Event(), "ready": Event(), "modifiers": modifiers,
               "mode": mode, "status": "Playback stopped."}
        if not modifiers:
            run["ready"].set()
        run["worker"] = Thread(target=self.play, args=(backend, run, item, test), daemon=True)
        run["worker"].start()
        self.active = run
        return True

    @staticmethod
    def play(backend, run, item, test):
        cancel = run["cancel"]
        held = {}
        mouse_down = None

        def press(key):
            owned = not (key in MODIFIERS and backend.already_down(key))
            if owned:
                backend.key(key, True)
            held[key] = owned

        def release(key):
            if held[key]:
                backend.key(key, False)
            del held[key]

        try:
            run["ready"].wait()
            if test and cancel.wait(3):
                return
            while not cancel.is_set():
                for step in item["steps"]:
                    if cancel.is_set():
                        return
                    action, value = step["action"], step["value"]
                    if action == "delay":
                        cancel.wait(value / 1000)
                    elif action == "press":
                        press(value)
                    elif action == "release":
                        release(value)
                    elif action == "combo":
                        added = [key for key in chord(value) if key not in held]
                        for key in added:
                            press(key)
                        for key in reversed(added):
                            release(key)
                    elif action in ("click", "hold_left"):
                        button = "left" if action == "hold_left" else value
                        backend.mouse_button(button, True)
                        mouse_down = button
                        if action == "hold_left":
                            cancel.wait(value / 1000)
                        backend.mouse_button(button, False)
                        mouse_down = None
                if run["mode"] == "Press once":
                    if not cancel.is_set():
                        run["status"] = f"Finished {item['name']}."
                    return
                cancel.wait(REPEAT_GAP_MS / 1000)
        except Exception as error:
            run["status"] = f"Playback failed. {error}"
        finally:
            try:
                if mouse_down is not None:
                    backend.mouse_button(mouse_down, False)
            except Exception as error:
                run["status"] = f"Could not release the mouse button. {error}"
            for key in reversed(held):
                if held[key]:
                    try:
                        backend.key(key, False)
                    except Exception as error:
                        run["status"] = f"Could not release {key}. {error}"
