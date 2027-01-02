#!/usr/bin/env python3
"""Goldbach conjecture check by trial division (Python reference).

For every even ``n`` in ``[4, LIMIT]``, find the smallest prime ``p``
such that ``n - p`` is also prime. The Goldbach conjecture predicts
such a pair exists for every even ``n > 2``.

Prints three lines, one per result:

1. how many even numbers in range were verified,
2. the largest even number with no representation found (0 if none),
3. the checksum: sum of the smallest such ``p`` over all verified ``n``.

The Lateralus port in ``port.ltl`` mirrors this algorithm exactly
(same trial-division primality test, same search order), so both
programs produce byte-identical output for the same ``LIMIT``.

Usage: ``python3 reference.py`` (LIMIT is fixed at 200000 so the
benchmark is reproducible).
"""

LIMIT = 200_000


def is_prime(n):
    """Return True if ``n`` is prime, by trial division over odd divisors."""
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    divisor = 3
    while divisor * divisor <= n:
        if n % divisor == 0:
            return False
        divisor += 2
    return True


def smallest_goldbach_prime(n):
    """Return the smallest prime p with ``n - p`` prime, or 0 if none.

    ``n`` must be even and >= 4. The pair (2, n - 2) is checked first,
    then odd primes p in increasing order up to n // 2.
    """
    if is_prime(n - 2):
        return 2
    candidate = 3
    while candidate <= n // 2:
        if is_prime(candidate) and is_prime(n - candidate):
            return candidate
        candidate += 2
    return 0


def main():
    verified = 0
    checksum = 0
    largest_unverified = 0
    for n in range(4, LIMIT + 1, 2):
        p = smallest_goldbach_prime(n)
        if p:
            verified += 1
            checksum += p
        else:
            largest_unverified = n
    print(verified)
    print(largest_unverified)
    print(checksum)


if __name__ == "__main__":
    main()
