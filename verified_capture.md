# EWEADN G5 Wired USB capture reference

Capture SHA-256 `62a7de1dfc48676ad943f200b3e888cb4bfe217774246ea57b6927a615752d1a`. Frame numbers refer to `g5_capture.pcapng`.
Frame 2 identifies VID:PID `30FA:1140` on USBPcap bus 3, device address 2.
All selected class control transfers use interface 1 and Feature report `07`.
Python and TShark matched each request and completion. A separate USBPcap
payload check verified the setup, report bytes and successful completion status.

## Startup and pre-apply GET_REPORT

Frames 1–6 are USB enumeration/configuration. The first class control request
is at 83.110394 s. Each apply starts with one GET_REPORT on EP0 IN, with
setup `A1 01 07 03 01 00 10 00` and no host report payload.

| Burst | GET request → reply | Exact 16-byte mouse reply | SET request range → final completion |
| --- | --- | --- | --- |
| 1 · RGB configuration | 32131 → 32132 | `07 00 60 09 36 00 07 6F 62 03 00 1F 03 00 00 08` | 32133–35561 → 35562 |
| 2 · Polling rate | 42253 → 42254 | `07 00 60 09 36 00 23 2F 23 00 00 1F 03 00 00 08` | 42255–45417 → 45420 |
| 3 · DPI stage | 47447 → 47448 | `07 00 60 09 36 00 03 2F 23 00 00 1F 03 00 00 08` | 47449–50611 → 50612 |

## Exact SET_REPORT sequence

Every SET_REPORT uses EP0 OUT with setup `21 09 07 03 01 00 08 00`.
For each block below in order, let `L H` be the little-endian base,
`J` the zero-based byte index, `V` its value, and `N` the block length minus one.
The trace contains one data report per byte in ascending index order before
each block's finish and commit.

```text
07 18 03 J  L H V  N    data
07 18 09 00 L H 00 N    finish
07 18 00 00 L H 00 00   commit
```

After the last block commit, each burst ends with these two payloads.

```text
07 18 10 00 00 00 00 00
07 18 00 00 00 00 00 00
```

Each burst has 697 data reports, 27 finishes, 27 block commits and two
final controls, for 753 SET_REPORTs and one GET_REPORT. All SET completions
have zero data bytes. The final `18/10` → zero-base `18/00` request gaps
are 15.825, 15.770 and 15.815 ms, respectively.

### Burst 1 block data in capture order

Lengths are decimal. `00 × N` means exactly N zero bytes.
Addresses absent from the table are omitted in the transfer.

| Base | Length | Data bytes |
| --- | ---: | --- |
| 0000 | 2 | `5A 03` |
| 0007 | 25 | `00 21 22 23 24 3F 2C 20 0B 09 00 00 30 08 6A DF 28 18 3F 64 00 A3 FF 01 00` |
| 0020 | 32 | `00 02 DF EF 5F 00 00 FF 41 FD 10 DF 00 FF FF FF 10 10 47 30 00 00 00 00 00 00 0F 00 00 00 00 00` |
| 0040 | 32 | `00 00 00 E1 21 22 23 24 25 2C 20 0B 09 00 00 00 21 22 23 24 25 2C 20 0B 09 00 00 00 00 00 00 00` |
| 0060 | 27 | `21 22 23 24 25 2C 20 0B 09 00 00 00 00 00 10 04 18 04 20 04 28 04 01 00 00 30 04` |
| 007F | 1 | `02` |
| 0098 | 6 | `40 00 00 00 00 00` |
| 00A0 | 32 | `00 × 32` |
| 00C0 | 32 | `00 00 00 00 00 00 00 00 00 82 00 00 00 00 04 00 82 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00` |
| 00E0 | 32 | `00 × 32` |
| 0100 | 32 | `00 × 32` |
| 0120 | 32 | `00 × 32` |
| 0140 | 32 | `00 × 32` |
| 0160 | 32 | `00 × 32` |
| 0180 | 32 | `00 × 32` |
| 01A0 | 32 | `00 × 32` |
| 01C0 | 32 | `00 × 32` |
| 01E0 | 32 | `00 × 32` |
| 0200 | 32 | `00 × 32` |
| 0220 | 32 | `00 × 32` |
| 0240 | 32 | `00 × 32` |
| 0260 | 32 | `00 × 32` |
| 0280 | 32 | `00 × 32` |
| 02A0 | 32 | `00 × 32` |
| 02C0 | 16 | `00 × 16` |
| 0400 | 10 | `01 00 85 F1 05 F6 00 00 E2 FF` |
| 0F80 | 2 | `00 × 2` |

### Apply differences

Burst 1 carries Constant mode and all configured color bytes. It is the first
configuration image in the trace, so the earlier RGB state and any change from
it are unknown. USBPcap provides transfer evidence without UI event or process IDs.
The mode byte at `001C` is carried by `07 18 03 15 07 00 A3 18`. The
color bytes at `0020–0031` use indices `00–11` of the `0020` block.

| Burst | Address | Prior captured write → new write | Exact SET_REPORT carrying the change |
| --- | --- | --- | --- |
| 2 · Polling rate | `001E` | `01 → 00` | `07 18 03 17 07 00 00 18` |
| 3 · DPI stage | `0017` | `28 → 38` | `07 18 03 10 07 00 38 18` |
| 3 · DPI stage | `0018` | `18 → 1C` | `07 18 03 11 07 00 1C 18` |

All other host data bytes and all block, finish, commit and final-control
positions match. Burst 3 retains the burst 2 rate byte. The full 753-report
sequence for each burst was reconstructed from this layout and checked against
every captured SET_REPORT payload in order.

## Comparison with protocol.md

| Field | Capture compared with static findings |
| --- | --- |
| Startup/read path | Each burst begins with an unprimed 16-byte GET. This confirms the static 16-byte request size on this trace and exceeds the 8-byte Feature framing used for SETs. No 8-byte address read, `18/05`, or 32-byte GET appears. The 16-byte replies lack the OpenMouse `24 5A A5` signature. Relative to the first reply, both later replies differ at offsets 6–9 only (zero-based). Their field meanings are unknown. |
| Baseline memory | No address-indexed readback precedes or follows the writes. The zeros at `0F80–0F81` are sent by the host as the final data block, followed by its finish and commit. The JSON preserves the first 16-byte device reply and the sparse host image with its provenance. The memory snapshot field is null. |
| Header `0000–0006` | `0000=5A` matches. `0001=03` has profile bits 5–6 clear, consistent with profile 0, and low bits 0–1 set with unknown meaning. `0002–0006` are omitted in all bursts, including the conditional `A5` at `0002`. |
| Keys and neighboring fields | `0007=00`. `0008–0010=21 22 23 24 3F 2C 20 0B 09`. `0011–0012=00 00` agrees with the static zero fields. The upper bits in the first seven actions are consistent with the static packed flags. `003A=0F`. The three extra action bytes `003B–003D` are zero. Physical routing and direction/symmetry meanings remain unresolved. |
| DPI stage values | `0013=30`, `0014=08`, `0015–0017=6A DF 28` in bursts 1–2, and `6A DF 38` in burst 3. The six codes decode to 1200, 2000, 3200, 4800, 7200, 12800 DPI initially. Burst 3 changes the fifth stage to 8000 DPI (`12 → 13` in hex). The two sets of codes match the local reset and current JSON, respectively. The meaning of `0014` remains unknown. |
| DPI selection and enable | `0018=18 → 1C` in burst 3. The low three bits move from index 0 to 4 and the upper bits preserve `18`. `0019=3F` enables all six stages throughout and agrees with the actual codec offset, while the OpenMouse coarse block label places stage flags at `001C`. |
| Timing and rate `001A–001F` | The ordered bytes are `64 00 A3 FF 01 00` in burst 1 and `64 00 A3 FF 00 00` in bursts 2–3. The previously unspecified bytes are `001A=64`, `001B=00`, `001D=FF` throughout. `64` equals the local JSON fire value of 100, with timing semantics unverified. `001F=00` agrees with static analysis. The mapped polling change at `001E` is 500 → 1000 Hz, consistent with reset/current `rateusbvalue` 2/3. The report value specifies the configured rate. |
| RGB mode, LED flags and brightness | `001C=A3` in every burst, consistent with Wired mode 2 (Constant), speed value 4, response bit clear and the active mode speed encoding. The reset mode 1 would encode `93`, which never appears at this address. `0033=30` retains bits 4–5 with bit 7 clear. Only the bit-7 mode extension has a static interpretation. `003E=00`, `003F=00`. Brightness bits 4–6 are zero as expected for value 7, and LED color 6 is packed as `000`. No off or response mode transition appears. Per-color enable interpretation remains unverified. |
| RGB channel order | For the six shared triples, the low nibbles in address order are `02F FF0 0F1 D0F 0FF F00` and the high nibbles are `00D E50 0F4 F1D 0FF F11`. All 13 DPI/LED color entries match the Wired RGB serializer and `floor((255−component)/16)` on the local JSON. For example, DPI color 0 is `#FFDE00` and packs to `0 2 F`. GRB would give `2 0 F` with the same quantizer. LED color 1 is `#16A9FF` and packs to `E 5 0`. OpenMouse reverses the first two DPI channels and scales decoded values by 17. Wire order is established. Optical output was unobserved. |
| Address coverage | Each burst uses 32-byte page boundaries and omits address gaps. The capture includes the full `00A0–02CF` table, ten bytes at `0400–0409`, and two at `0F80–0F81`. The OpenMouse description of a vendor apply covering `0000–02FF` plus the trailer differs from this sparse image. No `02D0–02FF`, `0F20`, `0FA0` or other addresses outside the listed blocks are written. |
| Commit and apply | The `18/03 → 18/09 → 18/00` forms match the static writer, including the count-minus-one field and the absence of a checksum byte. The first block commit has a zero base because its base is `0000`. The last block commit retains base `0F80`. The following global controls are `18/10` then zero-base `18/00`. No direct `13`, `12`, `11`, `09`, `17` or other top-level command is present. |

GET request-to-completion times were 151, 167 and 209 µs. The first SET request
followed the GET completion by 189, 249 and 137 µs, respectively. Firmware
timing, the current stored image, and persistence after apply remain unverified.

## Interrupt IN results

No target Interrupt IN payload starts with report ID `06`. The captured
nonempty completions are 26,532 seven-byte reports starting with `01` on
endpoint `81`, and 2,520 eight-byte reports starting with `03` on endpoint
`82`. This capture provides no evidence linking the static three-byte
`06` format to Feature `07`.
