"""Local Windows tray icon. Callbacks send messages to the Tk event loop."""
from queue import SimpleQueue
from threading import Event, Thread


class Tray:
    def __init__(self):
        self.icon = None
        self.ready = False
        self.closing = Event()
        self.events = SimpleQueue()

    def start(self):
        if self.icon is not None:
            return
        import pystray
        from PIL import Image, ImageDraw

        image = Image.new("RGBA", (64, 64))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((2, 2, 61, 61), radius=12, fill="#191F29")
        draw.line([(13, 46), (13, 19), (24, 33), (35, 19), (35, 46)], fill="#61E2BD", width=5)
        draw.polygon([(43, 22), (55, 32), (43, 42)], fill="#61E2BD")
        menu = pystray.Menu(
            pystray.MenuItem("Open G5 Wired", lambda icon, item: self.events.put(("open", "")), default=True),
            pystray.MenuItem("Stop macro playback", lambda icon, item: self.events.put(("stop", ""))),
            pystray.MenuItem("Quit G5 Wired", lambda icon, item: self.events.put(("quit", ""))),
        )
        self.icon = pystray.Icon("G5WiredMacros", image, "G5 Wired", menu)
        Thread(target=self.run, args=(self.icon,), daemon=True).start()

    def run(self, icon):
        def setup(current):
            try:
                if not self.closing.is_set():
                    current.visible = True
                    self.events.put(("ready", ""))
            except Exception as error:
                self.events.put(("error", str(error)))
                current.stop()
            finally:
                if self.closing.is_set():
                    current.stop()

        try:
            icon.run(setup=setup)
        except Exception as error:
            self.events.put(("error", str(error)))

    def close(self):
        self.closing.set()
        if self.icon is not None:
            self.icon.stop()
