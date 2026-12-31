#!/usr/bin/env python3
"""Flag subtitle cues faster than a configurable reading speed.

The deterministic workload synthesizes one million cues so that the compiled
Lateralus port has enough work to amortize process-startup cost.  Cue fields
are derived from the cue number, including multiline captions and zero-length
timings.  Output is a two-column stream: flagged cue number, then reading speed in
+hundredths of a character per second.  This keeps Python and Lateralus
which keeps Python and Lateralus on exact integer arithmetic.
"""

STEPS = 1_000_000
THRESHOLD_CPS_X100 = 1_500
REPORT_LIMIT = 8
MODULUS = 1_000_000_007


def start_time(cue: int) -> int:
    return (cue * 37) % 120_000


def duration_ms(cue: int) -> int:
    return 0 if cue % 251 == 0 else (cue * 23) % 6_000


def line_count(cue: int) -> int:
    return 1 + cue % 3


def characters(cue: int) -> int:
    lines = line_count(cue)
    return 10 + lines + (cue * 89) % 500


def cps_x100(cue: int) -> int:
    duration = duration_ms(cue)
    chars = characters(cue)

    if duration == 0:
        return chars * 1_000_000

    return (chars * 100_000) // duration


def main() -> None:
    flags = 0
    checksum = 0
    reported = 0
    cue = 1

    while cue <= STEPS:
        rate = cps_x100(cue)

        if rate > THRESHOLD_CPS_X100:
            flags += 1
            checksum = (checksum * 1003 + cue + rate) % MODULUS

            if reported < REPORT_LIMIT:
                print(cue)
                print(rate)
                reported += 1

        cue += 1

    print(flags)
    print(checksum)


if __name__ == "__main__":
    main()
