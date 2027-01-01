#!/usr/bin/env python3
"""Leibniz series pi (50-line port reference).

Estimates pi = 4 * sum_{k=0}^{N-1} (-1)^k / (2k + 1) and prints
``terms=<n>`` / ``pi_micro=<value>`` (pi scaled by 10**6 as an
integer; 3141592 means 3.141592).

All arithmetic is integer fixed point: term k is
``SCALE // (2k + 1)`` with SCALE = 10**15, signed terms are summed
in integers, pi_micro = ``4 * total // 10**9``.  Float summation is
avoided on purpose: alternating float sums may differ in the last
ulp across backends, integer sums are byte-identical everywhere.
SCALE = 10**15 keeps total < 10**15 and 4 * total < 2**63 (signed
64-bit safe) and the per-term truncation error (< 1 unit of
10**-15) far below one pi_micro unit.

The series converges slowly (error ~ 4/(2N)): 20,000,000 terms
take a few seconds in CPython, a fraction of a second compiled,
and pi_micro floors to 3141592 (true pi is 3141592.65... micro)
— pinned as computed, error ~5*10**-8 at the default N.

Run: python3 leibniz_pi.py [--terms N]
"""

import argparse
import sys

DEFAULT_TERMS = 20_000_000
SCALE = 10**15


def leibniz_pi(terms: int) -> tuple[int, int]:
    """Return (terms, pi_micro) for ``terms`` Leibniz terms."""
    if terms < 1:
        raise ValueError("terms must be >= 1")
    total = 0
    sign = 1
    denominator = 1
    for _ in range(terms):
        total += sign * (SCALE // denominator)
        sign = -sign
        denominator += 2
    return terms, 4 * total // 10**9


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terms", type=int, default=DEFAULT_TERMS)
    args = parser.parse_args(argv)
    terms, pi_micro = leibniz_pi(args.terms)
    print(f"terms={terms}")
    print(f"pi_micro={pi_micro}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
