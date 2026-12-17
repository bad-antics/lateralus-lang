#!/usr/bin/env python3
"""Count squarefree integers up to LIMIT by trial division on squares.

A positive integer n is squarefree when no prime square divides it.  Testing
every p >= 2 with p*p <= n is sufficient: if a composite square divided n,
the square of one of its prime factors would divide n too.

Expected output:
    limit: 500000
    squarefree: 303958
"""
from __future__ import annotations

LIMIT = 500_000


def is_squarefree(n: int) -> bool:
    """Return True when no square p*p (p >= 2) divides n."""
    p = 2
    while p * p <= n:
        square = p * p
        if n % square == 0:
            return False
        p += 1
    return True


def count_squarefree(limit: int) -> int:
    """Count squarefree integers in the inclusive range 1..limit."""
    count = 0
    for n in range(1, limit + 1):
        if is_squarefree(n):
            count += 1
    return count


def main() -> None:
    count = count_squarefree(LIMIT)
    print(f"limit: {LIMIT}")
    print(f"squarefree: {count}")


if __name__ == "__main__":
    main()
