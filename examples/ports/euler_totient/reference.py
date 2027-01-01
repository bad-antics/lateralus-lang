"""Summatory Euler totient — sum of phi(k) for k = 1..N.

phi(n) counts the integers in [1, n] coprime to n. Computed per number
by trial division over prime factors. Idiomatic Python, stdlib only.
"""

N = 30_000


def phi(n):
    """Euler's totient function via prime factorisation."""
    if n == 1:
        return 1
    result = n
    m = n
    p = 2
    while p * p <= m:
        if m % p == 0:
            while m % p == 0:
                m //= p
            result -= result // p
        p += 1
    if m > 1:
        result -= result // m
    return result


def main():
    total = 0
    for k in range(1, N + 1):
        total += phi(k)
    print(f"n = {N}")
    print(f"summatory_totient = {total}")


if __name__ == "__main__":
    main()
