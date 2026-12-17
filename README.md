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

Set up the mouse, apply the settings you want and close the app. Keep G5Wired running for Windows macros or USB 1D01 side-click translation. No account, ads, analytics or internet connection required.

## Installation

| Windows x64 | How to use it | Where your settings go |
| --- | --- | --- |
| [Installer](https://github.com/2738720/G5Wired/releases/latest/download/G5Wired-Setup-x64.exe) | Run Setup and open G5Wired from the Start menu. Desktop shortcut is optional. | `%LOCALAPPDATA%\G5Wired` |
| [Portable](https://github.com/2738720/G5Wired/releases/latest/download/G5Wired-Portable-x64.zip) | Extract the **entire folder** somewhere writable and run `G5Wired.exe`. Keep `_internal` with it. | Beside `G5Wired.exe` |

**Updating an installed copy** • Quit G5Wired, including the tray icon, and run the latest Setup over your existing installation. Keep the same installation folder. Your profile and macros stay in `%LOCALAPPDATA%\G5Wired`.

Both downloads include Python and all required libraries. The binaries are unsigned. SHA-256 checksums are included with each [release](https://github.com/2738720/G5Wired/releases/latest).

**Supported mouse** • EWEADN G5 **Wired** (`USB\VID_30FA&PID_1140`). Limited support is also available for matching USB 1D01 devices. Wireless models are untested.

> [!IMPORTANT]
> On a matching `30FA:1D01`, **Apply** sends one button or one group at a time. Select a row in Buttons, choose DPI or polling in Performance, or send the entire lighting group including both color banks. Out of the box on `30FA:1D01`, Side Back doesn't work and Side Forward cycles the RGB (or turns the light off if you hold it) because the mouse maps them to different slots than `30FA:1140`. Click **Buttons → Fix side buttons** once so both side buttons work normally as Back and Forward in Windows and games, even with G5Wired closed. Other writes are experimental and could disable the mouse. No onboard backup is available. The local profile does not track external changes.
>
> On `30FA:1D01` the live stage is unknown. Keep one copy of G5Wired open only if you haven't fixed the side buttons yet or if you want Windows macros or software **Back / Forward** translation. On `30FA:1140`, **Apply profile** writes the full captured template with your edits. This can overwrite manufacturer macro assignments and data, even if you only edited lighting. Check all tabs before applying, close the stock driver and keep the mouse plugged in until the transfer finishes. Opening the app and editing a local profile will not write to the mouse.

## Features

- **Mouse Lab** shows click intervals and previews swipes. Hold Middle, move at least 80 pixels in one direction and release. Fire works if mapped to Middle. In Macros, choose a Middle swipe trigger, save and enable the listener. Each direction runs once on release. Middle and Fire share these shortcuts and the original Windows action still runs. Leave Mouse Lab to activate swipes.
- **Lighting gradients** fill the six DPI and seven lighting colors. Ember spans deep red through yellow with no blue channel.

- **6 DPI stages** with individual colors, selectable values from 200 to 12,800 DPI and the option to disable unused stages.
- **Polling rate** with 125, 250, 500 and 1000 Hz options.
- **RGB lighting** with Constant, DPI Breathing, Cycle Breathing, Neon, Ambilight, Response and LED Off. Adjust brightness, speed and individual colors.
- **Button remapping** with an interactive mouse diagram. Use Identify button to check what Windows actually receives when you press a side button.
- **Macro Manager** with keyboard shortcuts, mouse clicks, timed left-click holds, delays, dry runs and a 3-second test countdown. Choose Press once, Hold to repeat or Toggle.
- **[Valorant burst macros](app/README.md#valorant-burst-macros)** covers the 12 tap and burst sidearms, SMGs and rifles, with shotguns, snipers and machine guns grayed out. Clicking a gun writes a hold-to-repeat burst directly to Side Forward, caps each gun at the shots that stay accurate, waits for recoil to reset between bursts and adds light jitter so the timing doesn't feel robotic.

<div align="center">
  <img src="docs/Valorant.png" alt="Valorant tab with per-gun burst limits and Side Forward auto-write" width="760" />
</div>

## Screenshots

| Performance & DPI Stages | RGB Lighting & Gradients |
| :---: | :---: |
| <img src="docs/Performance.png" alt="Six configurable DPI stages and polling rate" width="420" /> | <img src="docs/Lighting.png" alt="RGB lighting modes, gradient palettes, and custom colors" width="420" /> |
| **Mouse Lab** | **Macro Manager** |
| <img src="docs/MouseLab.png" alt="Mouse Lab click monitor and swipe gesture tester" width="420" /> | <img src="docs/Macros.png" alt="Macro Manager sequence editor and trigger bindings" width="420" /> |

### Does it save macros on the mouse?

The **Macros** tab and the **Valorant** tab work differently:

- **Valorant tab (saved on the mouse)**: Clicking a gun writes a left-click burst directly to the Side Forward button on the mouse. With **Hold repeat** on (the default), holding Side Forward keeps bursting with a full recoil reset pause between bursts, and letting go stops it right away instead of finishing the burst. Turn **Hold repeat** off if you just want one burst per press. Each gun is capped at the shots that stay accurate (Sheriff and Bandit are locked to 1, Vandal caps at 3 and defaults to 2, Phantom and Spectre go up to 4, and the rest cap at 2 or 3) and remembers your shot count separately. **Subtle jitter** varies the timing slightly without dropping below the reset time. **Write now** re-sends it with a fresh roll, and **Restore Forward** puts Side Forward back to normal Forward.
- **Macros tab (saved on Windows)**: Saves custom sequences locally in `macros.json` and pauses automatically while Valorant is running. Applying a button in **Buttons** only writes its base action.

Keep your original manufacturer profiles and exports. G5Wired cannot read back or back up pre-existing manufacturer onboard macros. On `30FA:1140`, **Apply profile** writes the full template (including its macro region and Fire button slot), which can overwrite onboard macro data. Using gameplay automation in online matches violates [Riot's Terms of Service](https://www.riotgames.com/en/terms-of-service) and risks an account ban.

### A few things worth knowing

- The **Macro shortcuts** switch starts off. Shortcuts pause during Valorant and while the Valorant tab has focus. The original button action still goes through. Macros run in Windows and stop when you quit G5Wired.
- Back up `user_profile.json`, `macros.json` and `valorant_profile.json` before moving between builds. Close the app before copying them.
- **Reset profile** loads the first captured profile locally. It doesn't reset the firmware.
- Some lighting effects and button assignments still need physical testing. Burst timings are estimates. [Riot prohibits unauthorized automation](https://www.riotgames.com/en/terms-of-service) and using gameplay macros can get your account banned.

## USB HID Protocol

A full USB 1140 Apply sends **753 HID Feature reports**. USB 1D01 uses smaller transfers for individual settings. The test suite compares every report byte for byte across three captured configurations. The repo includes just the G5 control transfers with relative timestamps and the configuration template, so you can run the tests without plugging in a mouse.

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
.\.venv\Scripts\python.exe -m unittest discover -s app -p "test_targeted.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s app -p "test_valorant.py" -v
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
