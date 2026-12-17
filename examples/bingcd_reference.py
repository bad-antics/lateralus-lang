#!/usr/bin/env python3
"""Sum of binary GCDs (Stein's algorithm) over all pairs (a, b) with
1 <= a <= N and 1 <= b <= N.

Stein's binary GCD replaces division with halving and subtraction:

    gcd(0, b) = b;  gcd(a, 0) = a
    gcd(2a, 2b) = 2 * gcd(a, b)
    gcd(2a, b) = gcd(a, b)              when b is odd
    gcd(a, b) = gcd(min, b - a)         when both odd

It is a branch-heavy, allocation-free scalar algorithm: the classic
workload where an ahead-of-time native build beats the interpreter by
orders of magnitude. The pair sum is a simple deterministic checksum
that exercises every one of the N*N calls with the exact integer
answer, so the two implementations must agree bit for bit.

Usage: python3 bingcd_reference.py [n]
"""

import sys


def binary_gcd(a, b):
    """Greatest common divisor via Stein's binary algorithm."""
    if a == 0:
        return b
    if b == 0:
        return a
    shift = 0
    while a % 2 == 0 and b % 2 == 0:
        a //= 2
        b //= 2
        shift += 1
    while a % 2 == 0:
        a //= 2
    while b != 0:
        while b % 2 == 0:
            b //= 2
        if a > b:
            a, b = b, a
        b -= a
    return a * (2 ** shift)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    total = 0
    for a in range(1, n + 1):
        for b in range(1, n + 1):
            total += binary_gcd(a, b)
    print(f"n: {n}")
    print(f"sum of gcd over all pairs: {total}")


if __name__ == "__main__":
    main()
