<div align="center">

# G5Wired

**A free, open-source Windows app for the EWEADN G5 Wired gaming mouse. Customize your DPI, polling rate, RGB, button mappings and macros 100% offline.**

[![Latest Release](https://img.shields.io/github/v/release/2738720/G5Wired?style=for-the-badge&color=00A896)](https://github.com/2738720/G5Wired/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/2738720/G5Wired/total?style=for-the-badge&color=4F6D7A)](https://github.com/2738720/G5Wired/releases)
[![Windows](https://img.shields.io/badge/Windows-x64-0078D4?style=for-the-badge)](#installation)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20Project-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/ovi33)

**[Download Installer](https://github.com/2738720/G5Wired/releases/latest/download/G5Wired-Setup-x64.exe) · [Download Portable ZIP](https://github.com/2738720/G5Wired/releases/latest/download/G5Wired-Portable-x64.zip) · [Report a Bug](https://github.com/2738720/G5Wired/issues)**

<img src="docs/Buttons.png" alt="G5Wired mouse diagram and button assignments" width="800" />

</div>

## Why G5Wired?

I wanted to change the DPI, set the RGB and remap the side buttons on my G5 without keeping the stock software running in the background. So I captured what the Windows driver sends to the mouse over USB and built G5Wired around it.

Set up the mouse, click **Apply to mouse** and close the app. If you use software macros, you can keep it running in the system tray. No account, ads, analytics or internet connection required.

## Installation

| Windows x64 | How to use it | Where your settings go |
| --- | --- | --- |
| [Installer](https://github.com/2738720/G5Wired/releases/latest/download/G5Wired-Setup-x64.exe) | Run Setup and open G5Wired from the Start menu. Desktop shortcut is optional. | `%LOCALAPPDATA%\G5Wired` |
| [Portable](https://github.com/2738720/G5Wired/releases/latest/download/G5Wired-Portable-x64.zip) | Extract the **entire folder** somewhere writable and run `G5Wired.exe`. Keep `_internal` with it. | Beside `G5Wired.exe` |

**Updating an installed copy** • Quit G5Wired, including the tray icon, and run the latest Setup over your existing installation. Keep the same installation folder. Your profile and macros stay in `%LOCALAPPDATA%\G5Wired`.

Both downloads include Python and all required libraries. The binaries are unsigned. SHA-256 checksums are included with each [release](https://github.com/2738720/G5Wired/releases/latest).

**Supported mouse** • EWEADN G5 **Wired** (`USB\VID_30FA&PID_1140`). Wireless models and other hardware revisions haven't been tested.

> [!IMPORTANT]
> If your G5 reconnects as `30FA:1D01`, the matching INSTANT device is detected in read-only mode. The stage is inferred from the normal G5 report. Apply stays disabled because the alternate ID's write protocol is unverified.
>
> G5Wired reads the active DPI stage only. **Apply to mouse** writes the entire local profile, including button assignments and lighting. Check all tabs before applying, close the stock driver and keep the mouse plugged in until the transfer finishes. Opening the app and clicking Refresh won't write anything.

## Features

- **6 DPI stages** with individual colors, selectable values from 200 to 12,800 DPI and the option to disable unused stages.
- **Polling rate** with 125, 250, 500 and 1000 Hz options.
- **RGB lighting** with Constant, DPI Breathing, Cycle Breathing, Neon, Ambilight, Response and LED Off. Adjust brightness, speed and individual colors.
- **Button remapping** with an interactive mouse diagram. Use Identify button to check what Windows actually receives when you press a side button.
- **Macro Manager** with keyboard shortcuts, mouse clicks, timed left-click holds, delays, dry runs and a 3-second test countdown. Choose Press once, Hold to repeat or Toggle.
- **Valorant timing presets** for Vandal, Phantom, Bulldog, Spectre and Stinger. Preview the calculated hold, pause and cycle time before saving. [Timing calculations and limitations](app/README.md#valorant-timing-presets).

<div align="center">
  <img src="docs/Performance.png" alt="Six configurable DPI stages and polling rate" width="760" />
</div>

### A few things worth knowing

- The background listener starts **OFF**. When enabled, shortcuts work globally and the original button action still goes through. Macros run in Windows and stop when you quit G5Wired.
- Back up `user_profile.json` and `macros.json` before moving between builds. Close the app before copying them.
- **Restore Factory Defaults** loads the first captured profile locally. It doesn't reset the firmware.
- Some lighting effects and button assignments still need physical testing. Burst timings are estimates. [Riot prohibits unauthorized automation](https://www.riotgames.com/en/privacy-notice) and using gameplay macros can get your account banned.

## USB HID Protocol

Each Apply sends **753 HID Feature reports**. The test suite compares every report byte for byte across three captured configurations. The repo includes just the G5 control transfers with relative timestamps and the configuration template, so you can run the tests without plugging in a mouse.

[Protocol documentation](protocol.md) · [Verified USB captures](verified_capture.md) · [User guide](app/README.md)

## Building from Source

On Windows x64 with Python 3.15 installed, run these commands from the repo folder in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
.\app\launch.bat
```

To run the tests and package both downloads, install Inno Setup 7 and add its compiler folder to PATH.

```powershell
.\.venv\Scripts\python.exe app\test_macros.py
.\.venv\Scripts\python.exe app\test_parity.py
.\.venv\Scripts\python.exe app\test_gui.py
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe packaging\build.py
```

The installer, portable ZIP and `SHA256SUMS.txt` are in `dist\`. You can also pass the full path to `ISCC.exe` as the first argument to `build.py`.

## Support G5Wired

If G5Wired got your side buttons working or finally let you turn off the RGB on your G5, consider buying me a coffee! It helps me pick up more mice to test and add support for other EWEADN models.

<div align="center">
  <a href="https://buymeacoffee.com/ovi33">
    <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" height="64" />
  </a>
  <br/>
  <sub><a href="https://buymeacoffee.com/ovi33">buymeacoffee.com/ovi33</a></sub>
</div>

## License

[MIT](LICENSE). G5Wired is an independent project and isn't affiliated with EWEADN or Riot Games.
