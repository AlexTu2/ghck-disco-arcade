#!/usr/bin/env python3
"""Decode the raw IR timing arrays in the ESPHome firmware config as NEC frames.

Read-only: it parses the YAML as text and never changes it.

    python tools/decode_ir.py                         # plain report
    python tools/decode_ir.py --markdown              # tables for docs/ir-codes.md
    python tools/decode_ir.py path/to/other.yaml

Exit code 0 when every array is a valid standard NEC frame at the expected
address, 1 otherwise. Timing notes do not change the exit code.

Standard library only. The firmware uses !secret and !lambda tags, so the file
is scanned with a regex and not loaded with a YAML parser.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "esphome" / "ghck-esp.yaml"

# Nominal NEC timings in microseconds.
HEADER_MARK = 9000
HEADER_SPACE = 4500
BIT_MARK = 562.5
ZERO_SPACE = 562.5
ONE_SPACE = 1687.5

FRAME_LEN = 2 + 32 * 2 + 1  # header pair, 32 bit pairs, trailing mark
HEADER_TOLERANCE = 0.20  # structural: outside this it is not an NEC header
NOTE_TOLERANCE = 0.10  # cosmetic: deviations above this are listed as notes
ONE_THRESHOLD = (ZERO_SPACE + ONE_SPACE) / 2  # 1125 us splits a 0 from a 1

BLOCK = re.compile(
    r'name:\s*"(?P<name>[^"]+)"'
    r"(?:(?!\n\s*- platform:).)*?"
    r"transmit_raw:"
    r"(?:(?!\n\s*- platform:).)*?"
    r"code:\s*\[(?P<code>[^\]]*)\]",
    re.DOTALL,
)


def extract(text: str) -> list[tuple[str, list[int]]]:
    """Return (button name, timings) for every transmit_raw block."""
    return [
        (m["name"], [int(v) for v in m["code"].replace("\n", " ").split(",") if v.strip()])
        for m in BLOCK.finditer(text)
    ]


def off_by(value: float, nominal: float) -> float:
    return abs(abs(value) - nominal) / nominal


def decode(timings: list[int]) -> dict:
    """Decode one array. 'errors' is empty when it is a standard NEC frame."""
    out: dict = {"errors": [], "notes": [], "bytes": None}
    errors, notes = out["errors"], out["notes"]

    if len(timings) != FRAME_LEN:
        errors.append(f"{len(timings)} entries, expected {FRAME_LEN}")
        return out

    # Marks are positive at even indexes, spaces negative at odd indexes.
    for i, t in enumerate(timings):
        if (i % 2 == 0) != (t > 0):
            errors.append(f"entry {i} ({t}) has the wrong sign for a {'mark' if i % 2 == 0 else 'space'}")
    if errors:
        return out

    if off_by(timings[0], HEADER_MARK) > HEADER_TOLERANCE:
        errors.append(f"header mark {timings[0]} is not ~{HEADER_MARK}")
    if off_by(timings[1], HEADER_SPACE) > HEADER_TOLERANCE:
        errors.append(f"header space {timings[1]} is not ~{HEADER_SPACE}")

    bits = []
    for n in range(32):
        mark, space = timings[2 + 2 * n], -timings[3 + 2 * n]
        bit = 1 if space > ONE_THRESHOLD else 0
        bits.append(bit)
        nominal_space = ONE_SPACE if bit else ZERO_SPACE
        if off_by(mark, BIT_MARK) > NOTE_TOLERANCE:
            notes.append(f"bit {n} mark {mark} us ({mark / BIT_MARK - 1:+.0%} vs {BIT_MARK:g})")
        if off_by(space, nominal_space) > NOTE_TOLERANCE:
            notes.append(f"bit {n} space {space} us ({space / nominal_space - 1:+.0%} vs {nominal_space:g})")
    if off_by(timings[-1], BIT_MARK) > NOTE_TOLERANCE:
        notes.append(f"trailing mark {timings[-1]} us")

    # NEC sends each byte least-significant bit first.
    data = [sum(bit << i for i, bit in enumerate(bits[b * 8 : b * 8 + 8])) for b in range(4)]
    out["bytes"] = data
    addr, addr_inv, cmd, cmd_inv = data
    if addr ^ addr_inv != 0xFF:
        errors.append(f"address 0x{addr:02X} and its inverse 0x{addr_inv:02X} do not match (extended NEC?)")
    if cmd ^ cmd_inv != 0xFF:
        errors.append(f"command 0x{cmd:02X} and its inverse 0x{cmd_inv:02X} do not match")

    out["header"] = (timings[0], -timings[1])
    out["marks"] = [timings[2 + 2 * n] for n in range(32)] + [timings[-1]]
    out["zeros"] = [-timings[3 + 2 * n] for n in range(32) if not bits[n]]
    out["ones"] = [-timings[3 + 2 * n] for n in range(32) if bits[n]]
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("config", nargs="?", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--markdown", action="store_true", help="print Markdown tables")
    parser.add_argument("--address", type=lambda s: int(s, 0), default=0x00, help="expected NEC address (default 0x00)")
    parser.add_argument("--count", type=int, default=15, help="expected number of arrays (default 15)")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):  # the tables use non-ASCII characters
        sys.stdout.reconfigure(encoding="utf-8")

    frames = extract(args.config.read_text(encoding="utf-8"))
    results = [(name, timings, decode(timings)) for name, timings in frames]

    failures = []
    if len(frames) != args.count:
        failures.append(f"found {len(frames)} arrays, expected {args.count}")
    by_command = defaultdict(list)
    for name, _, r in results:
        for e in r["errors"]:
            failures.append(f"{name}: {e}")
        if r["bytes"]:
            by_command[tuple(r["bytes"])].append(name)
            if r["bytes"][0] != args.address:
                failures.append(f"{name}: address 0x{r['bytes'][0]:02X}, expected 0x{args.address:02X}")
    for names in by_command.values():
        if len(names) > 1:
            failures.append(f"same frame sent by: {', '.join(names)}")

    def rng(values: list[int]) -> str:
        return f"{min(values)}–{max(values)}" if values else "n/a"

    if args.markdown:
        print("| Button | Address | ~Address | Command | ~Command | Fits standard NEC |")
        print("|---|---|---|---|---|---|")
        for name, _, r in results:
            b = r["bytes"]
            cells = [f"`0x{v:02X}`" for v in b] if b else ["n/a"] * 4
            print(f"| {name} | {' | '.join(cells)} | {'yes' if not r['errors'] else 'NO: ' + '; '.join(r['errors'])} |")
        print()
        print("| Button | Header mark / space (µs) | Bit marks (µs) | 0 spaces (µs) | 1 spaces (µs) | Notes |")
        print("|---|---|---|---|---|---|")
        for name, _, r in results:
            if not r["bytes"]:
                continue
            print(
                f"| {name} | {r['header'][0]} / {r['header'][1]} | {rng(r['marks'])} | {rng(r['zeros'])} "
                f"| {rng(r['ones'])} | {'; '.join(r['notes']) or 'none'} |"
            )
    else:
        for name, timings, r in results:
            b = r["bytes"]
            decoded = " ".join(f"{v:02X}" for v in b) if b else "undecodable"
            print(f"{name:<10} {decoded}  {'OK' if not r['errors'] else 'FAIL'}  ({len(timings)} entries)")
            for n in r["notes"]:
                print(f"{'':<10} note: {n}")

    stream = sys.stdout if args.markdown else sys.stderr
    print(file=stream)
    if failures:
        print("Does not fit:", file=stream)
        for f in failures:
            print(f"- {f}", file=stream)
        return 1
    print(
        f"All {len(frames)} arrays are standard NEC frames at address 0x{args.address:02X}, "
        f"each with a different command.",
        file=stream,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
