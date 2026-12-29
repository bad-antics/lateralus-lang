#!/usr/bin/env python3
"""Happy numbers census — reference implementation for examples/happy_numbers_port.ltl.

A number is happy when repeatedly replacing it with the sum of the squares of
its decimal digits reaches 1. Unhappy numbers all fall into the loop that
contains 4, so 4 is the stop signal as well as 1.

Census over 1..LIMIT: how many are happy, the total steps of the happy ones,
the longest run with the number that produced it, and the step histogram.

    python3 examples/happy_numbers_reference.py            # LIMIT from the constant
    python3 examples/happy_numbers_reference.py 1000       # override LIMIT
"""
from __future__ import annotations

import sys

LIMIT = 100_000


def digit_squares(n: int) -> int:
    total = 0
    while n > 0:
        digit = n % 10
        total += digit * digit
        n //= 10
    return total


def steps(n: int) -> int:
    """Steps to reach 1, or -1 when n is unhappy."""
    seen = 0
    while n != 1 and n != 4:
        n = digit_squares(n)
        seen += 1
    return seen if n == 1 else -1


def main() -> int:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else LIMIT
    happy = total_steps = 0
    longest, longest_n = -1, 0
    histogram = [0] * 64
    for n in range(1, limit + 1):
        count = steps(n)
        if count < 0:
            continue
        happy += 1
        total_steps += count
        histogram[count] += 1
        if count > longest:
            longest, longest_n = count, n
    print(happy)
    print(total_steps)
    print(longest_n)
    print(longest)
    for count, seen in enumerate(histogram):
        if seen:
            print(f"{count} {seen}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
