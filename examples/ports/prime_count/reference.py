"""Prime counting by trial division — reference implementation.

Counts primes <= N and sums them. Idiomatic Python, no imports.
"""

N = 300_000


def is_prime(n):
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    return True


def main():
    count = 0
    total = 0
    x = 2
    while x <= N:
        if is_prime(x):
            count += 1
            total += x
        x += 1
    print(f"n = {N}")
    print(f"primes = {count}")
    print(f"sum = {total}")


if __name__ == "__main__":
    main()
