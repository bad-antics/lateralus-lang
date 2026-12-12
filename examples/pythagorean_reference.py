#!/usr/bin/env python3
"""Count primitive Pythagorean triples whose perimeter stays under a limit.

Euclid's formula generates every primitive triple exactly once: for
integers m > n >= 1 with gcd(m, n) == 1 and m - n odd,

    (a, b, c) = (m*m - n*n, 2*m*n, m*m + n*n)

whose perimeter is 2*m*(m + n).  Counting (m, n) pairs is therefore
enough -- no multiplication tables, no sieves.

Usage:
    python3 pythagorean_reference.py [LIMIT ...]

With no arguments the program counts primitive triples for the
perimeters 100, 1,000 and 100,000,000.
"""

import sys


def gcd(a: int, b: int) -> int:
    """Euclid's algorithm, implemented inline to stay self-contained."""
    while b > 0:
        a, b = b, a % b
    return a


def primitive_count(perimeter_limit: int) -> int:
    """Count primitive triples with perimeter <= perimeter_limit."""
    count = 0
    m = 2
    # The smallest perimeter any triple from this m can have is
    # 2*m*(m+1) (at n = 1); once that passes the limit, stop.
    while 2 * m * (m + 1) <= perimeter_limit:
        # m - n must be odd, so n has the parity opposite to m.
        n = 1 if m % 2 == 0 else 2
        while n < m:
            if 2 * m * (m + n) <= perimeter_limit and gcd(m, n) == 1:
                count += 1
            n += 2
        m += 1
    return count


def main() -> None:
    limits = [int(x) for x in sys.argv[1:]] or [100, 1000, 100000000]
    for limit in limits:
        triples = primitive_count(limit)
        print("primitive triples with perimeter <= " + str(limit)
              + ": " + str(triples))


if __name__ == "__main__":
    main()
