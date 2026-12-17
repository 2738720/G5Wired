"""Keep frozen app data outside the packaged resources."""
import os
from pathlib import Path
import sys


def data_dir():
    if not getattr(sys, "frozen", False):
        return Path(__file__).parent
    folder = Path(sys.executable).parent
    if (folder / "installed.flag").is_file():
        folder = Path(os.environ["LOCALAPPDATA"]) / "G5Wired"
        folder.mkdir(parents=True, exist_ok=True)
    return folder
