## G5Wired v1.4.4

- Fixed the side buttons on USB 1D01. Out of the box Side Back did nothing and Side Forward cycled the RGB (or turned the light off if held) because 1D01 puts them on different slots. Click **Fix side buttons** in **Buttons** once to make both work as normal Back and Forward everywhere, even with G5Wired closed.
- Moved Valorant onboard bursts back onto **Side Forward** instead of the Fire button, and restored the Fire button to normal.
- Added **Hold repeat** (on by default). Hold Side Forward to keep bursting with a full recoil reset pause between bursts, and let go anytime to stop right away instead of finishing the burst. Turn it off if you just want one burst per click.
- Added light jitter to the reset pauses too, always staying above each gun's minimum reset time so it feels natural without hurting accuracy.
- Added per-gun shot caps based on when each weapon starts blooming, and remembered your shot count per gun. Sheriff and Bandit are locked to 1 shot with proper reset pauses (770 ms on Sheriff, 420 ms on Bandit), Vandal defaults to 2 (max 3), Phantom and Spectre go up to 4, and the rest cap at 2 or 3.
- Grayed out Shotguns (including Shorty), Snipers and Machine guns in the Valorant tab since burst macros aren't useful on them.

Using gameplay automation in online matches violates [Riot's Terms of Service](https://www.riotgames.com/en/terms-of-service) and risks an account ban.

**Upgrade** • Quit G5Wired from the tray and run [G5Wired-Setup-x64.exe](https://github.com/2738720/G5Wired/releases/download/v1.4.4/G5Wired-Setup-x64.exe) in the existing folder. For portable use, extract [G5Wired-Portable-x64.zip](https://github.com/2738720/G5Wired/releases/download/v1.4.4/G5Wired-Portable-x64.zip) to a fresh folder and copy over your `user_profile.json`, `macros.json` and `valorant_profile.json`. Windows x64 binaries are unsigned. Checksums are in `SHA256SUMS.txt`.

## G5Wired v1.4.1

- **Fire button onboard Valorant bursts** • Fixed onboard Valorant burst macros on `30FA:1D01` (and `30FA:1140`) by targeting the hardware-verified **Fire button** (`0x0010 = 0x0D`, slot 8 record `0x00F0`), leaving **Side Back** and **Side Forward** completely untouched.
- **Reliable click holds & Subtle jitter** • Increased click hold duration to `20 ms` (`18–24 ms` with **Subtle jitter**) so every burst shot registers reliably in Valorant. **Subtle jitter** (on by default) adds slight, natural variation to per-shot hold and inter-shot delays across all 20 weapons; click **Write now** or any gun to roll a fresh variation, or toggle it off for exact timings. **Restore Fire** resets the Fire button back to default (`0x09`).

**Upgrade** • Quit G5Wired from the tray and run [G5Wired-Setup-x64.exe](https://github.com/2738720/G5Wired/releases/download/v1.4.1/G5Wired-Setup-x64.exe) in the existing folder. For portable use, extract [G5Wired-Portable-x64.zip](https://github.com/2738720/G5Wired/releases/download/v1.4.1/G5Wired-Portable-x64.zip) to a fresh folder and copy over your `user_profile.json`, `macros.json`, and `valorant_profile.json`. Windows x64 binaries are unsigned. Checksums are in `SHA256SUMS.txt`.

## G5Wired v1.4.0

- **Valorant onboard burst macros** • Clicking any of the 20 weapons or changing the shot count in the **Valorant** tab now auto-writes a press-once left-click burst macro directly to your mouse's **Side Forward** button (`30FA:1140` and `30FA:1D01`), making it easy to switch weapons mid-match without leaving the tab or overwriting DPI, polling, or RGB settings.
- **Burst controls** • Added a **Write now** button for manual uploads, **Restore Forward** to reset Side Forward back to normal Forward, and a persistent **Auto-write burst to Side Forward** toggle (on by default; startup never writes automatically).
- **Scoped 1D01 support & UI updates (since v1.0.1)** • Matching `30FA:1D01` devices can apply individual buttons, DPI stages, polling rate, or lighting, and translate Windows Back/Forward side clicks while G5Wired runs. Added the persistent sidebar with live device status and Macro shortcuts toggle, color gradients, Mouse Lab, and Middle/Fire swipe shortcuts.

**Existing onboard macros & Riot ToS** • Custom software macros in the **Macros** tab still run in Windows and pause while Valorant runs. Onboard burst writes target macro slot 4 (`0x0400` / `0x00C8`) and Side Forward (`0x000C`); USB 1140 full-profile Apply can overwrite manufacturer macro data. There is no onboard backup or restore. Using gameplay automation in online matches violates [Riot's Terms of Service](https://www.riotgames.com/en/terms-of-service) and risks an account ban.

**Upgrade** • Quit G5Wired from the tray and run [G5Wired-Setup-x64.exe](https://github.com/2738720/G5Wired/releases/download/v1.4.0/G5Wired-Setup-x64.exe) in the existing folder. For portable use, extract [G5Wired-Portable-x64.zip](https://github.com/2738720/G5Wired/releases/download/v1.4.0/G5Wired-Portable-x64.zip) to a fresh folder and copy over your `user_profile.json`, `macros.json`, and `valorant_profile.json`. Windows x64 binaries are unsigned. Checksums are in `SHA256SUMS.txt`.

## G5Wired v1.3.0

- The new sidebar keeps device status and Macro shortcuts visible across tabs.
- Matching USB 1D01 devices can apply a single button, DPI settings, polling rate or lighting. Side clicks can translate Back and Forward in Windows while G5Wired runs.
- Try the new color gradients, Mouse Lab and swipe shortcuts.
- The Valorant practice tab previews 20 weapons. It sends no game input. G5Wired pauses software macros while it detects Valorant.

**Existing onboard macros** • Custom macro playback in G5Wired still requires Windows and the app running. USB 1140 full-profile writes can overwrite manufacturer macro data. USB 1D01 button writes can replace a binding. There is no onboard backup or restore. Experimental writes could disable your mouse.

**Upgrade** • Quit G5Wired from the tray and run [Setup](https://github.com/2738720/G5Wired/releases/download/v1.3.0/G5Wired-Setup-x64.exe) in the existing folder. For portable use, extract the [ZIP](https://github.com/2738720/G5Wired/releases/download/v1.3.0/G5Wired-Portable-x64.zip) to a new folder and copy over your profile, macros and practice settings. Windows x64 binaries are unsigned. Checksums are in SHA256SUMS.txt.

## G5Wired v1.0.1

G5Wired now recognizes the alternate USB identity `30FA:1D01` observed on a G5 Wired. Matching devices show **USB 1D01 / Read-only** and an estimated DPI stage. Apply stays disabled because profile writes have only been verified on `30FA:1140`. This update does not change firmware, restore the USB ID or fix detection in EWEADN Hub.

**Upgrade from v1.0.0** — Quit G5Wired from the tray and run [G5Wired-Setup-x64.exe](https://github.com/2738720/G5Wired/releases/download/v1.0.1/G5Wired-Setup-x64.exe) in the same installation folder. Your installed profile and macros are preserved. No uninstall is needed.

For portable use, extract the [portable ZIP](https://github.com/2738720/G5Wired/releases/download/v1.0.1/G5Wired-Portable-x64.zip) into a fresh folder and copy over your user_profile.json and macros.json. Windows x64 binaries are unsigned. Checksums are in SHA256SUMS.txt.

## G5Wired v1.0.0

First public release of **G5Wired** for the **EWEADN G5 Wired** (`30FA:1140`). Everything runs locally on Windows x64. No account, internet connection or separate Python install required.

### Which one should I download?

- **[G5Wired-Setup-x64.exe](https://github.com/2738720/G5Wired/releases/download/v1.0.0/G5Wired-Setup-x64.exe)** installs G5Wired for your Windows account and adds a Start menu shortcut.
- **[G5Wired-Portable-x64.zip](https://github.com/2738720/G5Wired/releases/download/v1.0.0/G5Wired-Portable-x64.zip)** keeps your settings in the same folder. Extract everything and launch `G5Wired.exe`.

### What's included

- **Performance** • 6 DPI stages, 200–12,800 DPI, per-stage colors and polling rates up to 1000 Hz.
- **RGB** • 7 lighting options including LED Off, adjustable speed, brightness and custom colors.
- **Buttons** • Interactive G5 diagram, remapping and a live button identification tool.
- **Macros** • Keyboard and mouse sequences, timed holds, delays, hotkeys, side button triggers and system tray controls.
- **Valorant** • Tap and burst timing previews for 5 weapons with adjustable pauses. Timings are estimates and using automation in-game risks a ban.

### Before you click Apply

The mouse reports the active DPI stage only. Review your settings first because **Apply to mouse writes the full profile**. Software macros need G5Wired running and the background listener enabled.

### Testing

Both Windows builds passed the desktop smoke test with simulated hardware. All **2,259 HID write reports** matched the three captured configurations. Some RGB effects and button mappings still need testing on hardware.

The binaries are unsigned. [SHA-256 checksums](https://github.com/2738720/G5Wired/releases/download/v1.0.0/SHA256SUMS.txt) are attached below.

If something doesn't work on your G5, [open an issue](https://github.com/2738720/G5Wired/issues) with your Windows version, mouse hardware ID and the setting you tried to change.

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20Project-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/ovi33)
