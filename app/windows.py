"""Windows distribution entry point."""
import sys

if "--smoke-test" in sys.argv:
    import traceback
    try:
        import hid
        import pystray
        import test_gui
        from macro_runtime import WindowsInput
        WindowsInput()
        test_gui.check()
    except Exception:
        from pathlib import Path
        Path("smoke-error.log").write_text(traceback.format_exc(), encoding="utf8")
        sys.exit(1)
else:
    from storage import data_dir
    import traceback
    try:
        from main import App
        App().mainloop()
    except Exception as error:
        (data_dir() / "startup-error.log").write_text(traceback.format_exc(), encoding="utf8")
        raise
