# EWEADN G5 Wired

Double-click **launch.bat**. Keep this folder beside the prepared `.venv` and
`baseline_config.json`. The launcher uses local Python, CustomTkinter and hidapi.
It never installs packages or checks for updates. Runtime needs no Internet.

- The header checks the wired G5 every 2.5 seconds. Refresh retries immediately.
  Stage 1–6 corresponds to GET byte 9 values 0–5. Only the active stage is read.
- Edits save to `user_profile.json` automatically, even when disconnected.
  The first profile starts at Burst 3 (stage 5, 8000 DPI, red, 1000 Hz).
- **Apply to mouse** sends a complete snapshot on a worker thread. Keep the
  mouse connected and close other mouse configuration tools during Apply.
  Changes made during Apply need a second Apply. Startup and Refresh never write.
- In Constant mode, edit the active DPI stage color. RGB uses four bits per
  channel. Colors recovered from the template are representative values.
  The other effects and button routing have not been physically verified.
- Buttons are listed by firmware slot. Default retains the original packed byte.
  Keep left click assigned. **Restore Factory Defaults** replaces all local
  settings with the first captured image (Burst 1, stage 1, 1200 DPI, 500 Hz).
  Click Apply to send it. This is a captured preset, not a firmware reset.

## Macros

Use the **Macros** tab to add a sequence of key presses, key releases, key
combos, mouse clicks, and delays in milliseconds. Select a step to update,
move, or remove it. **Save macro** writes the library to `macros.json` beside
the portable executable or in `%LOCALAPPDATA%\G5Wired` for an installed copy.
**Dry run** validates the sequence and reports its programmed delays.
**Test in 3 sec** plays the draft once with time to focus another window.

Assign a mouse trigger or enter a keyboard hotkey such as `Ctrl+Shift+F8`.
**Press once** plays one sequence. **Hold to repeat** plays until release.
**Toggle** repeats until the next press. Press once and Toggle wait for hotkey
modifiers to be released before playback. Windows combines modifiers you keep
held with the playback keys, so a single-key or mouse trigger is useful for
Hold to repeat. The original trigger event still goes to Windows. Mouse
triggers follow the OS-visible button after any onboard remapping.

The background listener starts off. Turn it on after saving bindings. Playback
runs one macro at a time. **Stop playback** cancels a run, and switching the
listener off cancels playback and disables triggers. **Minimize to system tray**
keeps the listener in its current state. The tray icon can reopen the window,
stop playback, or quit. Macros run locally through Windows input and use no
onboard macro storage. The starter presets ship unbound. The microphone preset
uses `Win+Alt+K` for apps that support the Windows mute shortcut.

## Valorant timing presets

**[Riot prohibits unauthorized automation](https://www.riotgames.com/en/privacy-notice).**
Using gameplay macros risks account suspension. The hub uses ordinary Windows
input. A game may ignore it. The listener is global and starts disabled.

Choose a weapon, firing mode and 1–6 rounds. One round gives a tap.
Open in Macros creates an editable draft. Review the trigger and save.
An occupied trigger leaves the new draft unbound. Check Buttons for any
onboard remap required before the side button can send Back or Forward.
Press once finishes a single burst. Hold to repeat cancels on trigger release,
including mid-burst, once the listener processes the release.

The offline table uses rounds per second from the VALORANT Wiki.

| Weapon | Hip | ADS | Magazine | Auto pause after release |
|---|---:|---:|---:|---:|
| [Vandal](https://wiki.playvalorant.com/en-us/Vandal) | 9.75 | 8.775 | 25 | 375 ms |
| [Phantom](https://wiki.playvalorant.com/en-us/Phantom) | 11 | 9.9 | 30 | 350 ms |
| [Bulldog](https://wiki.playvalorant.com/en-us/Bulldog) | 10 | native burst | 24 | 350 ms |
| [Spectre](https://wiki.playvalorant.com/en-us/Spectre) | 13.33 | 12 | 30 | 450 ms estimate |
| [Stinger](https://wiki.playvalorant.com/en-us/Stinger) | 16 | native burst | 20 | 450 ms estimate |

For N shots at rate R, the hold is round((N − 0.5) × 1000 / R) ms,
midway between shot N and the next shot assuming the first fires immediately.
Rifle pauses use historical recovery figures as a buffer after release.
SMG pauses are adjustable defaults because primary recovery was unverified.
The saved delay subtracts the runtime's 50 ms repeat gap. A 3-round Vandal
hip-fire burst uses a 256 ms hold and 325 ms delay for a nominal 631 ms cycle.
Timing cannot guarantee shot count or accuracy. Scheduling, spread, movement,
rate modifiers, balance updates and reloads can all change results.

## Local checks

From the project root run `.venv\Scripts\python.exe app\test_parity.py` and
`.venv\Scripts\python.exe app\test_gui.py`. Both use simulated HID.
Run `.venv\Scripts\python.exe app\test_macros.py` for local macro tests.
The parity test uses the included G5 transfer fixture when the original capture is absent.
For offline reinstalls use compatible local wheels and pip with
`--no-index --find-links PATH_TO_WHEELS -r app\requirements.txt`.

The driver pins all 27 sparse segments and uses 753 Feature reports per Apply.
Mode and speed use the documented bits of 0x001C. A successful send cannot
confirm every stored setting. See the parent protocol and capture notes for details.
