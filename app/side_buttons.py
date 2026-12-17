"""Translate the G5's vendor input reports into normal Windows side clicks."""
from threading import Event, Thread
import driver

BUTTONS = {0xf8: "x2", 0xf7: "x1"}


class SideButtons:
    def __init__(self, runtime):
        self.runtime = runtime
        self.enabled = True
        self.state = "Waiting"
        self.worker = None
        self.stop = Event()
        self.held = set()

    def update(self, pid):
        if pid != driver.ALT_PID or not self.enabled:
            self.stop.set()
            return
        if self.worker is None or not self.worker.is_alive():
            self.stop.clear()
            self.worker = Thread(target=self.read, daemon=True)
            self.worker.start()

    def close(self):
        self.stop.set()
        if self.worker:
            self.worker.join(timeout=1)

    def forward(self, name, down):
        if down == (name in self.held):
            return
        if down:
            self.held.add(name)
        else:
            self.held.discard(name)
        session = self.runtime.session
        if session is not None:
            # The normal listener ignores injected input. Route this physical
            # switch to it exactly once and only for an enabled session.
            self.runtime.events.put((session, "mouse", name, down))
        self.runtime.get_backend().mouse_button(name, down)

    def receive(self, data):
        if len(data) == 3 and data[0] == 6 and data[1] in BUTTONS and data[2] in (5, 0x85):
            self.forward(BUTTONS[data[1]], not bool(data[2] & 0x80))

    def release(self):
        for name in tuple(self.held):
            try:
                self.forward(name, False)
            except OSError:
                self.state = "Release failed"

    def read(self):
        import ctypes as ct
        from ctypes import wintypes as w
        kernel = ct.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.restype = w.HANDLE
        kernel.CreateMutexW.argtypes = [ct.c_void_p, w.BOOL, w.LPCWSTR]
        kernel.CloseHandle.argtypes = [w.HANDLE]
        ct.set_last_error(0)
        lock = kernel.CreateMutexW(None, False, r"Local\G5Wired.SideButtons.1D01")
        exists = ct.get_last_error() == 183
        device = None
        try:
            if not lock or exists:
                self.state = "Other copy open" if exists else "Unavailable"
                return
            device = driver._open_collection(driver.ALT_PID, page=0xff00)
            self.runtime.get_backend()
            self.state = "On"
            while not self.stop.is_set():
                data = device.read(3, 40)
                if data and not self.stop.is_set():
                    self.receive(data)
            self.state = "Off"
        except (OSError, ValueError, RuntimeError):
            self.state = "Unavailable"
        finally:
            self.release()
            if device:
                device.close()
            if lock:
                kernel.CloseHandle(lock)
