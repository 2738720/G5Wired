"""Run from the project root with PyInstaller and Inno Setup installed."""
import hashlib
from importlib.metadata import distribution
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

build = Path("build")
build.mkdir(exist_ok=True)
icon = Image.new("RGBA", (256, 256))
pen = ImageDraw.Draw(icon)
pen.rounded_rectangle((4, 4, 252, 252), radius=54, fill="#191C23")
pen.rounded_rectangle((62, 28, 194, 228), radius=64, outline="#94CAFF", width=16)
pen.rounded_rectangle((117, 60, 139, 110), radius=11, fill="#94CAFF")
pen.line((78, 146, 178, 146), fill="#94CAFF", width=14)
icon.save(build / "G5Wired.ico")

subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--windowed",
                "--name", "G5Wired", "--icon", "build/G5Wired.ico", "--collect-all", "customtkinter",
                "--hidden-import", "pystray._win32", "--hidden-import", "pynput.keyboard._win32",
                "--hidden-import", "pynput.mouse._win32", "--add-data", "baseline_config.json:.",
                "--add-data", "build/G5Wired.ico:.",
                "app/windows.py"], check=True)

dist = Path("dist")
app = dist / "G5Wired"
shutil.copy("app/LICENSE", app)
licenses = app / "licenses"
licenses.mkdir(exist_ok=True)
shutil.copy(Path(sys.base_prefix) / "LICENSE.txt", licenses / "Python.txt")
for name in ("customtkinter", "pynput", "pystray", "pillow", "hidapi", "darkdetect", "packaging", "six"):
    for file in distribution(name).files:
        if file.name.startswith(("LICENSE", "COPYING")):
            shutil.copy(file.locate(), licenses / f"{name}-{file.name}.txt")

portable = dist / "G5Wired-Portable-x64.zip"
shutil.make_archive(str(portable.with_suffix("")), "zip", dist, "G5Wired")
subprocess.run([sys.argv[1] if len(sys.argv) > 1 else "ISCC.exe", "/Qp", "packaging/setup.iss"], check=True)
with (dist / "SHA256SUMS.txt").open("w", encoding="ascii") as output:
    for path in (portable, dist / "G5Wired-Setup-x64.exe"):
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name, sep="  ", file=output)
