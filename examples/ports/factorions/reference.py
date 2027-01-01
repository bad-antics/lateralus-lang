"""Factorions — numbers equal to the sum of the factorials of their digits.

A factorion in base 10 satisfies n == sum(factorial(d) for d in digits(n)).
Known values: 1, 2, 145, 40585. Idiomatic Python, stdlib only.
"""

N = 100_000


def digit_factorial_sum(n):
    """Sum of factorials of the decimal digits of n."""
    total = 0
    while n > 0:
        total += FACTORIAL[n % 10]
        n //= 10
    return total


FACTORIAL = [1, 1, 2, 6, 24, 120, 720, 5040, 40320, 362880]


def main():
    found = []
    for candidate in range(1, N + 1):
        if digit_factorial_sum(candidate) == candidate:
            found.append(candidate)
    print(f"limit = {N}")
    print(f"count = {len(found)}")
    for value in found:
        print(value)


if __name__ == "__main__":
    main()
