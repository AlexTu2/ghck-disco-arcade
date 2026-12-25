# Infrared codes

The firmware sends 15 raw timing arrays, one per button on the disco light's remote. This page records
what each array decodes to. It is generated from [esphome/ghck-esp.yaml](../esphome/ghck-esp.yaml) by
[tools/decode_ir.py](../tools/decode_ir.py) and documents the firmware as it is. Nothing here changes it.

## Result

All 15 arrays are standard NEC frames at address `0x00`. Every command is different. None fails to fit.

Each array has 67 entries: a header mark and space, 32 data bits, and a trailing mark. The four data
bytes are sent least-significant bit first: address, inverted address, command, inverted command. In
every frame each byte and its inverse add up correctly (`byte XOR inverse = 0xFF`). The carrier is
38 kHz, set in the firmware.

| Button | Address | ~Address | Command | ~Command | Fits standard NEC |
|---|---|---|---|---|---|
| Power | `0x00` | `0xFF` | `0x45` | `0xBA` | yes |
| Stop Move | `0x00` | `0xFF` | `0x40` | `0xBF` | yes |
| Mod 1 | `0x00` | `0xFF` | `0x07` | `0xF8` | yes |
| Mod 2 | `0x00` | `0xFF` | `0x15` | `0xEA` | yes |
| Mod 3 | `0x00` | `0xFF` | `0x09` | `0xF6` | yes |
| Flash | `0x00` | `0xFF` | `0x19` | `0xE6` | yes |
| A1 | `0x00` | `0xFF` | `0x0C` | `0xF3` | yes |
| A2 | `0x00` | `0xFF` | `0x18` | `0xE7` | yes |
| A3 | `0x00` | `0xFF` | `0x5E` | `0xA1` | yes |
| A4 | `0x00` | `0xFF` | `0x08` | `0xF7` | yes |
| A5 | `0x00` | `0xFF` | `0x1C` | `0xE3` | yes |
| A6 | `0x00` | `0xFF` | `0x5A` | `0xA5` | yes |
| A7 | `0x00` | `0xFF` | `0x42` | `0xBD` | yes |
| Minus | `0x00` | `0xFF` | `0x52` | `0xAD` | yes |
| Plus | `0x00` | `0xFF` | `0x4A` | `0xB5` | yes |

## Timing

Nominal NEC timings are a 9000 µs header mark, a 4500 µs header space, 562.5 µs bit marks, and a space of
562.5 µs for a 0 or 1687.5 µs for a 1. The arrays are captures from the real remote, so they sit a little
off nominal. The script lists any bit that is more than 10% off.

| Button | Header mark / space (µs) | Bit marks (µs) | 0 spaces (µs) | 1 spaces (µs) | Notes |
|---|---|---|---|---|---|
| Power | 9280 / 4474 | 603–613 | 561–569 | 1635–1644 | none |
| Stop Move | 9278 / 4476 | 575–613 | 567–597 | 1636–1672 | none |
| Mod 1 | 9291 / 4474 | 575–611 | 589–596 | 1636–1672 | none |
| Mod 2 | 9371 / 4473 | 578–616 | 560–597 | 1634–1646 | none |
| Mod 3 | 9241 / 4472 | 573–609 | 560–596 | 1636–1644 | none |
| Flash | 9376 / 4473 | 575–612 | 588–596 | 1636–1645 | none |
| A1 | 9287 / 4476 | 575–613 | 570–596 | 1635–1671 | none |
| A2 | 9360 / 4532 | 606–618 | 561–570 | 1636–1650 | none |
| A3 | 9287 / 4478 | 603–611 | 561–569 | 1635–1644 | none |
| A4 | 9289 / 4476 | 575–613 | 588–597 | 1635–1667 | none |
| A5 | 9285 / 4474 | 603–663 | 561–568 | 1584–1644 | bit 24 mark 663 us (+18% vs 562.5) |
| A6 | 9305 / 4468 | 602–614 | 560–569 | 1634–1644 | none |
| A7 | 9299 / 4475 | 575–613 | 564–597 | 1635–1671 | none |
| Minus | 9267 / 4474 | 574–611 | 586–596 | 1635–1669 | none |
| Plus | 9312 / 4472 | 577–616 | 587–595 | 1635–1645 | none |

What stands out:

- **Headers and marks run long.** Header marks are 9241–9376 µs, 3–4% over nominal, and bit marks are
  mostly 575–618 µs against 562.5. All 15 arrays share this, which points to the capture, not to a
  different protocol.
- **A5 has one stretched pair.** Bit 24 is a 663 µs mark followed by a 1584 µs space. The pair adds up to
  2247 µs, which is what a 1 bit should take (2250 µs), so one edge was caught about 60 µs late. It
  still decodes as a 1 with a wide margin.
- **A2 has the longest header space**, 4532 µs. That is under 1% from nominal.
- **Each array is one frame.** None carries an NEC repeat code or a trailing gap.

## Regenerate

```bash
python tools/decode_ir.py              # short report, exit code 1 if any array does not fit
python tools/decode_ir.py --markdown   # the two tables above
```

CI runs the first form on every push, so a changed array that no longer decodes as a standard NEC frame
at address `0x00` fails the build. Update this page when the firmware file changes.
