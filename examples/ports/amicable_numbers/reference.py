"""Amicable numbers — find all amicable pairs with both members <= N.

Two distinct numbers a < b are amicable when the sum of the proper
divisors of a equals b and vice versa. Idiomatic Python, stdlib only.
"""

N = 10_000


def sum_proper_divisors(n):
    """Sum of divisors of n strictly less than n."""
    total = 1  # 1 is a proper divisor of every n > 1
    i = 2
    while i * i <= n:
        if n % i == 0:
            total += i
            other = n // i
            if other != i:
                total += other
        i += 1
    return total


def is_amicable(a, b):
    return a != b and sum_proper_divisors(a) == b \
        and sum_proper_divisors(b) == a


def main():
    pairs = []
    for a in range(2, N + 1):
        b = sum_proper_divisors(a)
        if b > a and b <= N and is_amicable(a, b):
            pairs.append((a, b))
    print(f"limit = {N}")
    print(f"pairs = {len(pairs)}")
    for a, b in pairs:
        print(f"{a} {b}")


if __name__ == "__main__":
    main()
