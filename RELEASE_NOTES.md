## G5Wired v1.4.4

- **Per-weapon accurate shot limits** • Enforced each gun's accurate burst ceiling before recoil and spread break off target based on current Valorant weapon tuning (Patch 11.08 / 13.00 / 13.11): `Sheriff` and `Bandit` are locked to `1` shot, `Classic`, `Ghost`, `Guardian`, and `Warden` cap at `2` shots, `Vandal`, `Bulldog`, `Frenzy`, and `Stinger` cap at `3` shots, and `Phantom` and `Spectre` cap at `4` shots. Shot counts are remembered per weapon with tuned defaults (`Vandal` `2`, `Phantom`/`Spectre` `3`, `Sheriff`/`Bandit`/`Guardian` `1`).
- **Recalibrated full-reset timings** • Updated **Sheriff** full recoil reset to `750 ms` (`770 ms` pause between shots so consecutive taps stay at first-bullet accuracy instead of compounding firing error), updated **Bandit** (`400 ms` per Patch 13.00), **Classic** (`280 ms`), **Ghost** (`330 ms`), **Frenzy** (`300 ms`), and **Stinger** (`325 ms`), and added multi-shot recovery padding for semi-auto and slower rifles.
- **Grayed-out non-macro weapons** • Grayed out and disabled selection for **Shorty**, **Shotguns** (`Bucky`, `Judge`), **Sniper rifles** (`Marshal`, `Outlaw`, `Operator`), and **Machine guns** (`Ares`, `Odin`) in the **Valorant** tab while preserving the 4-column buy-menu layout.

## G5Wired v1.4.3

- **Hold-to-repeat Valorant bursts with full recoil reset** • Added a **Hold repeat** switch (on by default) to the **Valorant** tab using the mouse's hardware cycle-until-release binding (`0x0E` with `record[1] |= 0x80`) so holding **Side Forward** continuously fires bursts with each weapon's full recoil/chamber reset pause between bursts (`395 ms` Vandal 1–3 shot, `370 ms` Phantom, per-gun values across all 20 weapons), stops immediately on release (even mid-burst), and restarts from Shot 1 on the next press.
- **Light inter-burst jitter** • With **Subtle jitter** on, **Hold repeat** writes 4–5 slightly varied burst cycles where every recoil-reset wait stays at or above the weapon's minimum full-reset duration (`+0` to `+8–22 ms`).

## G5Wired v1.4.2

- **Fixed `30FA:1D01` Side Back & Side Forward hardware mapping** • Hardware testing on `30FA:1D01` revealed that **Side Back** maps to EEPROM slot 6 (`0x000E`, shipped disabled as `0x20`) and **Side Forward** maps to slot 7 (`0x000F`, shipped as `DPI Up` `0x0B` — which caused short presses to restart the RGB cycle and long presses to toggle LEDs off). Added per-PID slot mapping plus **Buttons → Fix side buttons** (`repair_sides`) so both side buttons operate natively as `Back (0x04)` / `Forward (0x05)` without LED side effects or background software.
- **Valorant onboard bursts back on Side Forward** • **Valorant → Auto-write to Side Forward**, **Write now**, and **Restore Forward** now program Side Forward's real hardware slot (`0x000F` / `0x00E6` on `30FA:1D01`; `0x000C` / `0x00C8` on `30FA:1140`) with `18–24 ms` holds and **Subtle jitter**.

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
