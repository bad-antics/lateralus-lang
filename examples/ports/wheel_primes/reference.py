#!/usr/bin/env python3
"""Idiomatic ~50-line Python reference: 6k+/-1 wheel primality & twin-prime checksum."""


def is_prime(n: int) -> int:
    if n < 2:
        return 0
    if n == 2:
        return 1
    if n == 3:
        return 1
    if n % 2 == 0:
        return 0
    if n % 3 == 0:
        return 0
    d = 5
    while d * d <= n:
        if n % d == 0:
            return 0
        if n % (d + 2) == 0:
            return 0
        d += 6
    return 1


def scan_primes(limit: int) -> None:
    prime_count = 0
    twin_count = 0
    checksum = 0
    prev_prime = 0
    n = 2
    while n <= limit:
        if is_prime(n) == 1:
            prime_count += 1
            if prev_prime > 0:
                if n - prev_prime == 2:
                    twin_count += 1
            checksum = (checksum * 131 + n) % 1000000007
            prev_prime = n
        n += 1
    print(limit)
    print(prime_count)
    print(twin_count)
    print(checksum)


if __name__ == "__main__":
    scan_primes(500000)
