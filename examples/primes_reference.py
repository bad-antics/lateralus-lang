#!/usr/bin/env python3
"""primes_reference.py — reference implementation (Python 3).

Counts the primes below LIMIT by trial division with a 6k+-1 wheel.
Pure scalar loops: no arrays, no sieve, no memoization.

Usage: python3 primes_reference.py [limit]
"""
import sys


def is_prime(n: int) -> bool:
    """Trial division with a 6k+-1 wheel."""
    if n < 2:
        return False
    if n < 4:
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


def count_primes_below(limit: int) -> int:
    """Count primes strictly below limit."""
    count = 0
    for n in range(2, limit):
        if is_prime(n):
            count += 1
    return count


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 2_000_000
    count = count_primes_below(limit)
    print(f"limit: {limit}")
    print(f"primes below limit: {count}")


if __name__ == "__main__":
    main()
