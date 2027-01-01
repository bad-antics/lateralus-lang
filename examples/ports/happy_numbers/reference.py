"""Happy numbers — numbers whose repeated digit-square sum reaches 1.

A happy number eventually reaches 1 when you repeatedly replace it
with the sum of the squares of its decimal digits; unhappy numbers
fall into the cycle 4 -> 16 -> 37 -> 58 -> 89 -> 145 -> 42 -> 13 -> 4.
Idiomatic Python, stdlib only.
"""

N = 100_000
MAX_STEPS = 200  # far more than any <= 1e9 value needs to settle


def digit_square_sum(n):
    """Sum of the squares of the decimal digits of n."""
    total = 0
    while n > 0:
        digit = n % 10
        total += digit * digit
        n //= 10
    return total


def is_happy(n):
    """True when the digit-square iteration of n reaches 1."""
    steps = 0
    while n != 1 and steps < MAX_STEPS:
        n = digit_square_sum(n)
        steps += 1
    return n == 1


def main():
    happy = []
    for candidate in range(1, N + 1):
        if is_happy(candidate):
            happy.append(candidate)
    print(f"limit = {N}")
    print(f"count = {len(happy)}")
    for value in happy:
        print(value)


if __name__ == "__main__":
    main()
