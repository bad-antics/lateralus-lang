#!/usr/bin/env python3
"""Total count of prime factors (with multiplicity) of every n in [2, LIMIT).

Omega(n) is the number of prime factors of n counted with multiplicity:
Omega(12) = Omega(2*2*3) = 3. Summing Omega over a range is the classic
"how many times must we divide" workload: for every n we trial-divide by
2, 3, then every 6k+-1 candidate up to sqrt(m), counting divisions.

The straight loop is O(LIMIT * sqrt(LIMIT) / ln(LIMIT)) divisions, which
is exactly the kind of pure scalar arithmetic a native compiler turns
into a tight register loop.

Usage: python3 omega_reference.py [limit]
"""

import sys


def omega(n):
    """Number of prime factors of n counted with multiplicity."""
    total = 0
    m = n
    while m % 2 == 0:
        total += 1
        m //= 2
    while m % 3 == 0:
        total += 1
        m //= 3
    i = 5
    while i * i <= m:
        while m % i == 0:
            total += 1
            m //= i
        while m % (i + 2) == 0:
            total += 1
            m //= i + 2
        i += 6
    if m > 1:
        total += 1
    return total


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
    total = 0
    count = 0
    for n in range(2, limit):
        total += omega(n)
        count += 1
    print(f"limit: {limit}")
    print(f"numbers counted: {count}")
    print(f"total prime factors: {total}")


if __name__ == "__main__":
    main()
