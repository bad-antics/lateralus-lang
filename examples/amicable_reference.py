#!/usr/bin/env python3
"""Amicable numbers below LIMIT.

d(n) is the sum of proper divisors of n: every divisor below n,
including 1 but not n itself. A pair (a, b) with a < b is amicable
when d(a) == b and d(b) == a, and both members then belong to exactly
one such pair. The classic examples below 10000 are (220, 284),
(1184, 1210), (2620, 2924), (5020, 5564) and (6232, 6368); their
members sum to 31626, the answer to Project Euler problem 21.

Usage: python3 amicable_reference.py [limit]
"""

import sys


def d(n):
    """Sum of proper divisors of n."""
    total = 1
    i = 2
    while i * i <= n:
        if n % i == 0:
            total += i
            partner = n // i
            if partner != i:
                total += partner
        i += 1
    return total


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
    amicable_sum = 0
    pairs = 0
    a = 2
    while a < limit:
        b = d(a)
        if b > a and b < limit and d(b) == a:
            print("amicable pair: " + str(a) + " + " + str(b))
            amicable_sum += a + b
            pairs += 1
        a += 1
    print("limit: " + str(limit))
    print("amicable pairs found: " + str(pairs))
    print("sum of amicable numbers: " + str(amicable_sum))


main()
