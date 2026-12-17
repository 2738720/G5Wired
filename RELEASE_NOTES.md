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
