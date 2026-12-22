#!/usr/bin/env python3
"""Maximum bouquets from a row of flowers — reference for the Lateralus port.

A bouquet is k adjacent flowers of the same type. Flowers can be grouped only
with the neighbours they already have, so each run of one type gives
floor(run_length / k) bouquets and nothing crosses a type boundary.

    python3 examples/flower_bouquets_reference.py            # sample row
    python3 examples/flower_bouquets_reference.py --stdin    # one type per line, then k
"""
from __future__ import annotations

import sys

FLOWERS = [1, 1, 2, 2, 2, 1, 1, 2, 2, 2, 2, 1, 1, 1, 1]
BOUQUET_SIZE = 2


def max_bouquets(flowers: list[int], k: int) -> int:
    if k <= 0:
        return 0
    total = 0
    run = 0
    previous = None
    for kind in flowers:
        if kind == previous:
            run += 1
        else:
            total += run // k
            run = 1
            previous = kind
    total += run // k
    return total


def main() -> int:
    if "--stdin" in sys.argv:
        rows = [int(line) for line in sys.stdin if line.strip()]
        k = rows.pop()
        print(max_bouquets(rows, k))
        return 0

    print(max_bouquets(FLOWERS, BOUQUET_SIZE))
    print(max_bouquets([1, 1, 1, 1], 2))
    print(max_bouquets([], 3))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
