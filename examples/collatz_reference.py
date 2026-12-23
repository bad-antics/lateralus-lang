#!/usr/bin/env python3
"""collatz_reference.py — reference implementation (Python 3).

Finds the starting number below LIMIT with the longest Collatz chain.
Pure scalar loops, no memoization, no arrays.

Usage: python3 collatz_reference.py [limit]
"""
import sys


def chain_len(n: int) -> int:
    """Number of steps for n to reach 1 under the Collatz map."""
    steps = 0
    while n != 1:
        if n % 2 == 0:
            n = n // 2
        else:
            n = 3 * n + 1
        steps += 1
    return steps


def longest_below(limit: int) -> tuple[int, int]:
    """Return (best_start, best_len) for all starts in [1, limit)."""
    best, best_len = 0, 0
    for i in range(1, limit):
        c = chain_len(i)
        if c > best_len:
            best, best_len = i, c
    return best, best_len


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000
    best, best_len = longest_below(limit)
    print(f"limit: {limit}")
    print(f"longest chain start: {best}")
    print(f"chain length: {best_len}")


if __name__ == "__main__":
    main()
