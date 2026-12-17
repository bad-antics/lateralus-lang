#!/usr/bin/env python3
"""Scan Carmichael numbers up to LIMIT via Korselt's criterion (1899).

A composite odd integer n > 2 is a Carmichael number (OEIS A002997) iff n is
squarefree and (n - 1) % (p - 1) == 0 for every prime factor p of n.

Expected output:
    limit: 1000000
    count: 43
    sum: 12694725
"""
from __future__ import annotations

LIMIT = 1_000_000


def is_carmichael(n: int) -> bool:
    """Return True iff n satisfies Korselt's squarefree + divisibility criterion."""
    if n < 561 or n % 2 == 0:
        return False
    rem = n
    nm1 = n - 1
    factor_count = 0
    p = 3
    while p * p <= rem:
        if rem % p == 0:
            rem //= p
            if rem % p == 0:
                return False
            if nm1 % (p - 1) != 0:
                return False
            factor_count += 1
        p += 2
    if rem > 1:
        if rem == n or nm1 % (rem - 1) != 0:
            return False
        factor_count += 1
    return factor_count >= 3


def count_carmichael(limit: int) -> int:
    count = 0
    for n in range(3, limit + 1, 2):
        if is_carmichael(n):
            count += 1
    return count


def sum_carmichael(limit: int) -> int:
    total = 0
    for n in range(3, limit + 1, 2):
        if is_carmichael(n):
            total += n
    return total


def main() -> None:
    print(f"limit: {LIMIT}")
    print(f"count: {count_carmichael(LIMIT)}")
    print(f"sum: {sum_carmichael(LIMIT)}")


if __name__ == "__main__":
    main()
