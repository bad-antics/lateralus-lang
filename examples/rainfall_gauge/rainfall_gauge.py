#!/usr/bin/env python3
"""Rainfall gauge reference: aggregate cumulative readings in tenths of a mm."""
import sys

UNITS = "tenths_of_a_millimeter"
DEFAULT_READINGS = [0, 3, 5, 0, 2]


def aggregate(readings: list[int]) -> tuple[int, int, list[int]]:
    """Return (total, resets, storm_totals) from cumulative integer readings."""
    if any(r < 0 for r in readings):
        raise ValueError("readings must be non-negative integers")
    total = 0
    resets = 0
    prev = 0
    seg = 0
    storms: list[int] = []
    for r in readings:
        if r < prev:
            storms.append(seg)
            seg = r
            total += r
            resets += 1
        else:
            seg += r - prev
            total += r - prev
        prev = r
    storms.append(seg)
    return total, resets, storms


def format_report(total: int, resets: int, storms: list[int]) -> str:
    """Format the deterministic key=value report shared with the Lateralus port."""
    lines = [f"units={UNITS}"]
    for i, storm in enumerate(storms):
        lines.append(f"storm_{i}_tenths_mm={storm}")
    lines.append(f"total_tenths_mm={total}")
    lines.append(f"resets={resets}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    """Run the reference on argv readings or the canonical deterministic input."""
    readings = [int(arg) for arg in argv] if argv else DEFAULT_READINGS
    try:
        print(format_report(*aggregate(readings)))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
