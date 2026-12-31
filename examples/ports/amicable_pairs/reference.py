#!/usr/bin/env python3
"""Print every amicable pair with both members at most 10000."""

LIMIT = 10_000


def proper_divisor_sum(n: int) -> int:
    total = 1
    divisor = 2
    while divisor * divisor <= n:
        if n % divisor == 0:
            total += divisor
            partner = n // divisor
            if partner != divisor:
                total += partner
        divisor += 1
    return total


def main() -> None:
    pairs: list[tuple[int, int]] = []
    for a in range(2, LIMIT + 1):
        b = proper_divisor_sum(a)
        if b > a and b <= LIMIT and proper_divisor_sum(b) == a:
            pairs.append((a, b))
    for a, b in pairs:
        print(a)
        print(b)
    print(LIMIT)
    print(len(pairs))

if __name__ == "__main__":
    main()
