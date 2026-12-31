#!/usr/bin/env python3
"""Summatory Euler totient by per-number trial division."""

LIMIT = 30_000


def phi(n: int) -> int:
    value = n
    remaining = n
    divisor = 2
    while divisor * divisor <= remaining:
        if remaining % divisor == 0:
            value -= value // divisor
            while remaining % divisor == 0:
                remaining //= divisor
        divisor += 1
    if remaining > 1:
        value -= value // remaining
    return value


def main() -> None:
    total = 0
    for number in range(1, LIMIT + 1):
        total += phi(number)
    print(LIMIT)
    print(total)


if __name__ == "__main__":
    main()
