#!/usr/bin/env python3
"""Stock span — reference implementation for examples/stock_span.ltl.

For each day the span is the number of consecutive days up to and including
that day whose price is less than or equal to the day's own price.

This is the original, written the obvious way: every day walks backwards until
it meets a higher price. That is O(n^2) on a falling edge and the reason the
port is worth having.

    python3 benchmarks/reference/stock_span.py            # sample output
    python3 benchmarks/reference/stock_span.py --stdin    # one price per line
"""
from __future__ import annotations

import sys


def spans(prices: list[int]) -> list[int]:
    out = []
    for i, price in enumerate(prices):
        width = 1
        j = i - 1
        while j >= 0 and prices[j] <= price:
            width += 1
            j -= 1
        out.append(width)
    return out


def main() -> int:
    if "--stdin" in sys.argv:
        prices = [int(line) for line in sys.stdin if line.strip()]
        print(spans(prices))
        return 0

    sample = [10, 4, 5, 90, 120, 80]
    print(spans(sample))
    print(sum(spans(sample)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
