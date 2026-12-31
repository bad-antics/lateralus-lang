"""Smith numbers — a census below 100_000.

A Smith number is a composite whose digits add up to the same total as the
digits of its prime factors, counted with multiplicity.  4937775 is the
classic example: 4+9+3+7+7+7+5 = 42 and 4937775 = 3 * 5 * 5 * 65837, whose
digits also add up to 42.

The scan factors every integer below 100_000 by trial division, prints the
first ten Smith numbers and then the total count.
"""

LIMIT = 100_000
SHOW = 10


def digit_sum(n: int) -> int:
    """Sum of the decimal digits of n."""
    total = 0
    while n > 0:
        total += n % 10
        n //= 10
    return total


def prime_factors(n: int) -> list[int]:
    """Prime factors of n with multiplicity, by trial division."""
    factors = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            factors.append(d)
            n //= d
        d += 1
    if n > 1:
        factors.append(n)
    return factors


def is_smith(n: int) -> bool:
    """True when n is composite and its digit sum matches its factors'."""
    factors = prime_factors(n)
    if len(factors) < 2:
        return False
    return digit_sum(n) == sum(digit_sum(f) for f in factors)


def main() -> None:
    smith = [n for n in range(4, LIMIT) if is_smith(n)]
    for n in smith[:SHOW]:
        print(n)
    print(len(smith))


if __name__ == "__main__":
    main()
