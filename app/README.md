# EWEADN G5 Wired

Double-click **launch.bat**. Keep this folder beside the prepared `.venv` and
`baseline_config.json`. The launcher uses local Python, CustomTkinter and hidapi.
It never installs packages or checks for updates. Runtime needs no Internet.

- The sidebar checks the wired G5 every 2.5 seconds. The connection status updates automatically.
  The 1140 reports a stage estimate. On 1D01 byte 9 cycles through seven values, so the app hides the estimate.
- Edits save to `user_profile.json` automatically, even when disconnected.
  The first profile starts at Burst 3 (stage 5, 8000 DPI, red, 1000 Hz).
- On USB 1D01 **Apply** writes a selected button, DPI group, polling rate or lighting group. USB 1D01 maps physical **Side Back** to slot 6 (`0x000E`) and **Side Forward** to slot 7 (`0x000F`). Click **Fix side buttons** in **Buttons** to program native **Back (`0x04`)** and **Forward (`0x05`)** directly on the mouse so neither button cycles RGB or needs background translation.
- After fixing native side buttons on USB 1D01, Windows Back and Forward work even with G5Wired closed. You can also toggle **Back / Forward** in **Buttons** for legacy vendor-report translation on unpatched mice.
- On USB 1140 **Apply profile** sends a complete snapshot on a worker thread. Keep the
  mouse connected and close other mouse configuration tools during Apply.
  Changes made during Apply need a second Apply. Startup never writes.
- In Constant mode, edit the active DPI stage color. RGB uses four bits per
  channel. Colors recovered from the template are representative values.
  The other effects and button routing have not been physically verified.
- Buttons are listed by firmware slot. Default retains the original packed byte.
  Keep left click assigned. **Reset profile** replaces all local
  settings with the first captured image (Burst 1, stage 1, 1200 DPI, 500 Hz).
  On USB 1D01 you must review each group separately. This preset does not reset firmware.

## Macros

**Preserving existing onboard macros** • The manufacturer software can upload macro data. USB 1140 full-profile writes include a fixed captured record at 0x0400. They can overwrite your existing macro. USB 1D01 targeted writes skip that region, but changing a button can replace its binding. Default means the captured setting, not the current contents of the mouse. G5Wired cannot back up or restore manufacturer macros.

Use the **Macros** tab to add a sequence of key presses, key releases, key
combos, mouse clicks, and delays in milliseconds. Select a step to update,
move, or remove it. **Save macro** writes the library to `macros.json` beside
the portable executable or in `%LOCALAPPDATA%\G5Wired` for an installed copy.
**Check steps** validates the sequence and reports its programmed delays.
**Run once in 3 sec** plays the draft once with time to focus another window.

Assign a mouse trigger or enter a keyboard hotkey such as `Ctrl+Shift+F8`.
**Press once** plays one sequence. **Hold to repeat** plays until release.
**Toggle** repeats until the next press. Press once and Toggle wait for hotkey
modifiers to be released before playback. Windows combines modifiers you keep
held with the playback keys, so a single-key or mouse trigger is useful for
Hold to repeat. The original trigger event still goes to Windows. Mouse
triggers follow the OS-visible button after any onboard remapping.

The **Macro shortcuts** switch in the sidebar starts off. Turn it on after saving bindings. Playback
runs one macro at a time. **Stop playback** cancels a run, and switching the
switch off cancels playback and disables triggers. **Minimize to tray**
keeps the switch in its current state. The tray icon can reopen the window,
stop playback, or quit. Macros run locally through Windows input and use no
onboard macro storage. The starter presets ship unbound. The microphone preset
uses `Win+Alt+K` for apps that support the Windows mute shortcut.

## Valorant burst macros

Click any of the 12 active tap or burst guns (sidearms except Shorty, SMGs and rifles) or change the shot count to preview the timing and write an onboard left-click burst macro to **Side Forward**. Shorty, Shotguns, Sniper rifles and Machine guns are grayed out. Side Back, Fire, DPI, polling rate and lighting stay untouched.

Each gun enforces a burst limit before recoil and bloom take over and remembers its own shot count: `Sheriff` and `Bandit` are locked to `1`, `Classic`, `Ghost`, `Guardian` and `Warden` cap at `2`, `Vandal`, `Bulldog`, `Frenzy` and `Stinger` cap at `3` (`Vandal` defaults to `2`), and `Phantom` and `Spectre` cap at `4` (default `3`).

- **Hold repeat** (on by default) keeps bursting while you hold Side Forward, waiting for each gun's full recoil reset between bursts (`770 ms` on Sheriff, `420 ms` on Bandit, `395 ms` on 2-shot Vandal, `370 ms` on 3-shot Phantom). Letting go stops it right away, even mid-burst. Turn it off for one burst per click.
- **Subtle jitter** (on by default) slightly varies click holds (`18-24 ms`), shot gaps and reset waits across cycles while always staying above the minimum reset time. Turn it off for exact base timings.
- **Write now** sends a fresh copy right away (even if Auto-write is off) and re-rolls jitter.
- **Restore Forward** sets Side Forward back to normal Forward and turns Auto-write off.
- **Auto-write**, **Hold repeat** and **Subtle jitter** save alongside your selected weapon, per-weapon shot counts and preview key in `valorant_profile.json`. Startup never writes to the mouse.

G5Wired still checks Windows process names every half second, including in the tray. When it detects `VALORANT.exe` or `VALORANT-Win64-Shipping.exe`, it stops playback and pauses **software** macro shortcuts and tests across apps (two consecutive checks without either process restore the switch setting). Software shortcuts also pause when the Valorant tab has focus or a process check fails. Onboard burst macros, onboard settings, and ordinary Back/Forward translation remain independent.

The burst timings start at zero and use the nearest millisecond to `shot index × 1000 / primary rounds per second`, capped at magazine size. These are estimates and do not model recoil, accuracy, ADS, or rate changes. See [weapon stats](https://valorant.gs/weapons/) and [Riot patch 13.11](https://playvalorant.com/en-us/news/game-updates/valorant-patch-notes-13-11/). Process checks can lag or miss renamed executables. [Riot's Terms](https://www.riotgames.com/en/terms-of-service) prohibit unauthorized automation.

## Local checks

From the project root run `.venv\Scripts\python.exe app\test_parity.py`,
`.venv\Scripts\python.exe app\test_macros.py`,
`.venv\Scripts\python.exe -m unittest discover -s app -p "test_targeted.py" -v`,
`.venv\Scripts\python.exe -m unittest discover -s app -p "test_valorant.py" -v`, and
`.venv\Scripts\python.exe app\test_gui.py`. All use simulated HID.
The parity test uses the included G5 transfer fixture when the original capture is absent.
For offline reinstalls use compatible local wheels and pip with
`--no-index --find-links PATH_TO_WHEELS -r app\requirements.txt`.

The driver pins all 27 sparse segments and uses 753 Feature reports per Apply.
Mode and speed use the documented bits of 0x001C. A successful send cannot
confirm every stored setting. See the parent protocol and capture notes for details.
