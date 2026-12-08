#!/usr/bin/env python3
"""nqueens_reference.py — Idiomatic ~45-line N-Queens bitmask solver & checksum."""
import time


def solve(cols: int, d1: int, d2: int, all_mask: int) -> int:
    """Count placements recursively using column and diagonal bitmasks."""
    if cols == all_mask:
        return 1
    total = 0
    avail = all_mask & ~(cols | d1 | d2)
    while avail:
        bit = avail & -avail
        avail -= bit
        total += solve(cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1, all_mask)
    return total


def count_nqueens(n: int) -> int:
    """Return total distinct solutions for an n x n board."""
    return solve(0, 0, 0, (1 << n) - 1)


def main() -> int:
    """Verify small boards and benchmark N=13 across 5 iterations."""
    assert count_nqueens(4) == 2
    assert count_nqueens(8) == 92
    t0 = time.perf_counter()
    checksum = 0
    for _ in range(5):
        checksum += count_nqueens(13)
    elapsed = time.perf_counter() - t0
    print(f"n=13 checksum(5x)={checksum}")
    print(f"elapsed={elapsed:.4f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
