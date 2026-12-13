#!/usr/bin/env python3
"""Count squarefree positive integers up to a limit via trial division.

A positive integer n is squarefree if no prime square p*p divides it.
This reference sieves the primes up to sqrt(limit) once, then tests
each candidate in [1, limit] against those prime squares, stopping as
soon as p*p exceeds the candidate.

See examples/squarefree_port.ltl for the native Lateralus port.
"""
import math

LIMIT = 500_000


def sieve_primes(n):
    """Return all primes <= n using the Sieve of Eratosthenes."""
    is_prime = bytearray([1]) * (n + 1)
    is_prime[0:min(2, n + 1)] = bytes(min(2, n + 1))
    for p in range(2, math.isqrt(n) + 1):
        if is_prime[p]:
            is_prime[p * p :: p] = bytes(len(is_prime[p * p :: p]))
    return [p for p in range(2, n + 1) if is_prime[p]]


def is_squarefree(n, prime_squares):
    """A number is squarefree if no p*p (p prime) divides it."""
    for sq in prime_squares:
        if sq > n:
            break
        if n % sq == 0:
            return False
    return True


def count_squarefree(limit):
    """Count squarefree integers in the inclusive range [1, limit]."""
    prime_squares = [p * p for p in sieve_primes(math.isqrt(limit))]
    return sum(1 for n in range(1, limit + 1) if is_squarefree(n, prime_squares))


def main():
    count = count_squarefree(LIMIT)
    print(f"limit: {LIMIT}")
    print(f"squarefree: {count}")


if __name__ == "__main__":
    main()
