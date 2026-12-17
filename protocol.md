# EWEADN G5 Wired — USB HID

**Confirmed G5 Wired** by matching the only present Windows HID mouse to the
standalone Wired driver's device list. The USB product string alone is generic.

| Field | Observed value |
| --- | --- |
| VID / PID | `0x30FA:0x1140` (12538 / 4416 decimal) |
| Product string | `"USB GAMING MOUSE "` (one trailing space) |
| Release | `0x0100` |
| Wired driver | `Ndevice.json` → `NDevice[0]`, name decoded from `UITextName` as `EWEADN G5` |
| Driver identifiers | `N+1_IST-GM3`, chip `A825`, folder `MouseA` |

## Verified report framing

Read-only enumeration with hidapi and Windows HidP capabilities.
Offsets below include the report ID at byte 0. Lengths are HID report lengths.

| Interface | Page / usage | Type | Byte 0 | Payload | Total |
| --- | --- | --- | --- | --- | --- |
| MI_01 | FF01 / 0001 | Feature | 07 | bytes 1–7, seven 8-bit values | 8 bytes |
| MI_01 | FF00 / 0001 | Input | 06 | bytes 1–2, two 8-bit values | 3 bytes |

All page, usage and report IDs in the table are hexadecimal. Neither vendor
collection exposes an Output report. FF01 is the only collection with a
Feature report. WebHID takes the report ID separately from the payload.
The meaning of input 06 and any relationship to feature 07 remain unknown.

MI_00 is the standard mouse (0001 / 0002). MI_01 also exposes keyboard
(0001 / 0006), system control (0001 / 0080) and consumer control (000C / 0001).

## Static comparison — no HID access

**NEVER write any report or address on this mouse.** This is evidence for
offline decoding only. Even OpenMouse's “read” issues SetFeature writes.
No driver or repository code was run and no HID device was opened in this review.

**Verified** means present in the cited source, shipped files or x86 code.
Only the earlier enumeration above describes the attached hardware.
**Unverified** includes firmware acceptance, persistence and safe operation.
**Exact equivalence is unverified.** The framing and several fields match,
but the implementations differ. OpenMouse lists 30FA PIDs 1440, 1E01 and
7F7F, not 1140. Its hardware observations cannot establish G5 behavior.

- [OpenMouse source](https://github.com/OpenMouse-Project/mouse-protocol/tree/69cc6b9d3476b5c5914bbe3df3c4b4162640a303)
  in `tmp_openmouse`, commit `69cc6b9d3476b5c5914bbe3df3c4b4162640a303`.
  See `src/instant/protocol.ts` (constants 59–155, codecs 197–416, frames
  431–601, status 635+), `src/drivers/instant/a825-hid.ts` and `docs/instant-a825.md`.
- Wired inventory under `tmp_webhid/wired/app` — DevDock.exe, DuiLib.dll,
  UIFeatureEffect.dll, fftw3f.dll, fmt.dll, libcrypto-3.dll, libcurl.dll, zlib1.dll.
  Main settings under `res/MouseDock/MouseA/Config` include DeviceFeature.ini,
  MouseConfig.json, ResetMouseConfig.json, DpiColor.json and led.json.
  Also see MouseKeySel.json, macroConfig.json and Ndevice.json.
- Code locations below are DevDock.exe preferred virtual addresses (base
  400000), not device addresses. Addresses, opcodes and byte values are hex.
  UI indices, action IDs, lengths, DPI and Hz are decimal.

### Verified transport and command evidence

- Only DevDock.exe among these binaries imports HidD_SetFeature / GetFeature
  (IAT 4E6748 / 4E6744). The image builder at 46CAF0 groups contiguous
  addresses in runs of at most 32 bytes bounded by 32-byte pages (471800).
  It calls 456250 at 4718BE. SetFeature calls at 4562DC, 456341 and 456384
  match the OpenMouse block writer. OpenMouse permits lengths 1–256.
- Frame fields by byte index, including report ID, are [0] 07, [1] command,
  [2..7] six parameters, unused bytes normally zero. For command 18,
  [2] is the subcommand, [3] zero-based index, [4..5] little-endian base,
  [6] data and [7] count minus one. Subcommand 03 carries each data byte.
  09 finishes with zero index/data and retained last index. 00 commits
  with retained base and zero index/data/last. 10 and 00 with all remaining
  fields zero also appear as mode controls (4563BC–456489).
- **Checksum verified for these frames** — no extra checksum, XOR or CRC.
  Byte 7 is a length field in block data. Image validation, magic values
  and any firmware-side integrity checks are **Unverified**.
- **Read hazard verified** — 471A50 targets 0F80, length 2. It sends 03
  with zero data then 00 before 05 requests via SetFeature (471B02),
  GetFeature (471B1A, 8 bytes, reply byte 1), then a zero-base 00.
  OpenMouse likewise uses zero-data 03 setup and 05 requests. Whether
  setup changes persistent data is **Unverified**. Never probe this way.
- **Status unverified** — OpenMouse expects a 32-byte status form with ID,
  firmware and sensor words and magic 24 5A A5. DevDock also requests 16
  (46D41C, 4560E3) or 32 bytes (456126, 456171). These sizes exceed the
  observed 8-byte Feature report. No association with input 06 established.
- **Other IDs verified in code** — 471D90 constructs 12 then 11 (apply).
  Mode zero uses byte 2 = DPI / 8, byte 3 = 0. Other mode uses DPI / 16
  high byte then low byte. DevDock truncates positive divisions, OpenMouse
  rounds and rejects overflow in mode zero. This differs from stored gears.
  4553B0 builds 09 with two selector/action bytes and 455420 builds 17
  with a big-endian word. 13 occurs at 40293A and 48F6E1. OpenMouse's
  live lighting notice uses 13 with parameters 00, mode (54 for off),
  07, brightness byte, 03, FF. **Unverified** as a universal G5 layout.

### Configuration address map

OpenMouse declares a 1000-hex-byte window (0000–0FFF). Its named block
starts are 0000 header, 0007 keys, 001C stage flags, 0020/0028 colors,
0030 sensor, 003A direction, 003E lighting and 0F80 trailer. These coarse
labels overlap settings. The actual codec uses 0019 for stage enables.
The Wired builder also constructs extended records outside those blocks.

| Offset | Verified Wired static evidence | Unverified or differing details |
| --- | --- | --- |
| 0000–0006 | 5A header, profile low two bits shifted to bits 5–6 of 0001, conditional A5 at 0002 | Other flags and identity fields |
| 0007–0012 | 0007 flags, 0008–0010 nine action bytes, 0011–0012 zero in this path | Physical order and alternate profiles |
| 0013–0019 | Six gear codes, selection and mask below | 0014 and unrelated flags |
| 001A–001F | Timing fields, mode at 001C, rate at 001E, 001F zero | Timing depends on status. Preserve all unknown bits |
| 0020–0031 | Six shared color triples | OpenMouse reverses first two channels |
| 0032–0039 | 0033 bit 7 extends the Wired mode | Other flags, sensor interpretation |
| 003A–003F | Direction/options, three extra actions at 003B–003D, color and brightness | Full direction and symmetry mapping |
| 0040–009F | Additional config fields | Incomplete semantics |
| 00A0–02CF | 560-byte table, 56 records of 10 bytes | Record flags and unused slots |
| 0400 onward | Variable event allocation | Exact extent, reserved space and playback |
| 0F80, 0FA0 | Special paths at 471567 and 471608 | Trailer, version and other metadata semantics |

### DPI and polling — Verified static mappings

DeviceFeature.ini [Chip] contains 23 one-based rows of DPI and firmware
code. 472B00 looks up the middle triple value, converts the numeric string
and stores its byte. Codes skip decimal 11. The INI's separate DPI_SET
defaults differ from MouseConfig.json. Neither file is a live readback.

| JSON gear | 6 | 10 | 12 | 14 | 17 | 23 |
| --- | --- | --- | --- | --- | --- | --- |
| DPI | 1200 | 2000 | 3200 | 4800 | 7200 | 12800 |
| Code (hex) | 06 | 0A | 0D | 0F | 12 | 18 |

- 46D1DE–46D55D matches OpenMouse. For stage i = 0…5, code bit 4 goes
  to bit i of 0013. Low nibbles pair at 0015–0017, even stage high.
  The listed defaults give 30 and 6A DF 28. 0018 bits 0–2 hold cruseldpi
  (0). 0019 bit i reflects triple element 0 (all enabled gives 3F).
- 472AA2–472AC7 and 46D6AB map rateusbvalue 0/1/2/3 to 001E values
  07/03/01/00. OpenMouse maps these to 125/250/500/1000 Hz respectively.
  JSON 2 implies 500 Hz. **Unverified** actual cadence and active stage.

### RGB — Verified serializer, Unverified visual effects

led.json LedEn enables only 0, 1, 2, 6, 7, 12 and 13. These match the
set bits in LED_MODE_SW_EN=12359. 472560, 46D5EF and 46DE1D encode the
following fields with the extended configuration enabled (46C869, 46C890).
Values below exclude speed. Bit 7 of 0033 is shown separately.

| ID | Name | Enabled | 001C base | 0033 bit 7 |
| --- | --- | --- | --- | --- |
| 0 | DPI Breathing | yes | 80 | 0 |
| 1 | Cycle Breathing | yes | 90 | 0 |
| 2 | Constant | yes | A0 | 0 |
| 3 | Flowing Water | no | B0 | 0 |
| 4 | Mono Water | no | C0 | 0 |
| 5 | CometTail | no | D0 | 0 |
| 6 | Neon | yes | E0 | 0 |
| 7 | Ambilight | yes | F0 | 0 |
| 8 | Flashing | no | 80 | 1 |
| 9 | Star Trek | no | 90 | 1 |
| 10 | Ripple | no | A0 | 1 |
| 11 | Enraptured | no | B0 | 1 |
| 12 | Response | yes | 98 | 0 |
| 13 | LED Off | yes | retained mode + low bits 7 | retained |

- Normally 001C bits 0–2 = frequencyvalue minus 1 (1–6). Response
  sets bit 3. Off clears bit 3 and forces low bits 7 without assigning
  a new mode selector. **Unverified** prior selector on initialization.
  OpenMouse calls F0 Wave and treats D0 or 0033 bit 7 as Off. Its six
  modes cannot represent this table. Disabled entries are code paths only.
- 472BD7 and 46E1FB give 003F bits 4–6 = 7 minus brightnessvalue (1–7).
  OpenMouse labels levels 15/30/45/60/75/90/100%. JSON mode 1, speed 4,
  brightness 7 give 001C = 93 and brightness bits zero.
- 472B4D–472EB7 and 46D728 onward extract packed color bits 16–23,
  8–15, 0–7 in order. For AARRGGBB this is RGB. Each component becomes
  floor((255 − component) / 16). Alpha is ignored. At 0020 + 3i the low
  nibbles hold DPI color i and the high nibbles LED color i (i = 0…5).
  LED color 6 uses 003E high/low then 003F low. OpenMouse decodes DPI
  as inverted GRB and scales by 17. **Unverified** actual LED channel
  order, per-color enable flags and effects of disabled controls.

### Buttons and macros

- **Verified** — DeviceFeature.ini [KEYMAP] gives KeyNum 8 and K1…K8
  mapping 1,2,3,5,4,8,6,9. JSON Click0…12 each have four entries.
  The action loop at 472FB0 processes four banks of twelve slots.
  46CDB5 onward and 46E04C onward pack the base action plus
  ((flagA + 2 × flagB) << 5) in one byte when extended flags apply.
- **Verified** — jump table 473E6C maps decimal IDs 0–28 directly.
  MouseKeySel.json identifies 0 none, 1 left, 2 middle, 3 right, 4 back,
  5 forward, 6 DPI loop, 7 desktop, 8 double click, 9 fire, 11/12 DPI
  up/down, 16 LED toggle, 20 Fn, 21 LED loop and 23–26 profiles.
  IDs 29–39 use 0F plus respective auxiliary words 0223, 0183, 018A,
  00E9, 00EA, 00B6, 00B5, 00E2, 00CD, 0192, 00B7. IDs 40–48 use 0D.
  IDs 50/60/100 initially select 0E for subtype 2, else 0D. ID 150
  (Click3 first entry) selects 1F for subtype 2, else 1E (473D02).
  **Unverified** final overrides, auxiliary placement and physical routing.
- **Verified upload path** — mousekeyMacro holds host GUID references.
  Action 50 resolves macro data. 46F244 starts allocation at 0400.
  Record +5 holds address low and +6 bits 0–5 address high (46FC20).
  4706C4–47130B processes extended actions, packs event data and inserts
  it into the same address map consumed at 4718BE. This supports onboard
  macro storage. **Unverified** independent playback with DevDock closed,
  power-cycle retention, software-only actions and complete event grammar.

### Never write — all regions and opcodes

No hardware protection boundary or safe writable range was established.
Treat the entire address space as protected, including header/identity,
unknown flags, gaps, macro data, the 0F20 boundary check, 0F80 trailer,
0FA0 and beyond, and everything outside the reference window. Never erase,
zero-fill, replay or probe. This includes 18 subcommands 00/03/05/09/10,
09/11/12/13/17, additional driver commands 0B/14/15/16/1C and every
unknown opcode. No firmware, bootloader or recovery command is verified.

## Evidence and limits

- [Vendor driver listing](https://www.eweadn.com/pages/driver-download) links the
  [standalone G5 Wired package](https://file.eweadn.cn/product-drive/新版G5有线驱动EWEADN%20G5.%5B20260804%5D.exe).
  Extracted statically under `tmp_webhid/wired/`. Device record in
  `app/res/Home/Icons/Ndevice.json`. No JavaScript files in the extracted tree.
- Wired package SHA-256 `1bd9fa1197007cc1de9cd4a6f675b281d98951fee65c938b150fdca09019b41d`.
- E HUB 3.0 listed different IDs (43172/43173 and 8789 decimal). Its scripts were excluded.
