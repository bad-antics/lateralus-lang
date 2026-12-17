#!/usr/bin/env python3
"""Collatz (3n+1) total-steps sum.

For every n in 1..LIMIT, follow the Collatz sequence down to 1 and count
the steps. Reports the limit, how many numbers were processed, the total
step count, and the largest step count with the n that produced it.

    $ python3 collatz_reference.py
    limit: 100000
    numbers processed: 100000
    total steps: 10753840
    max steps: 350 (n = 77031)
"""

LIMIT = 100000


def steps(n):
    """Count the Collatz steps from n down to 1."""
    count = 0
    m = n
    while m != 1:
        if m % 2 == 0:
            m = m // 2
        else:
            m = 3 * m + 1
        count += 1
    return count


def main():
    total = 0
    max_steps = 0
    max_n = 0
    for n in range(1, LIMIT + 1):
        s = steps(n)
        total += s
        if s > max_steps:
            max_steps = s
            max_n = n
    print("limit: " + str(LIMIT))
    print("numbers processed: " + str(LIMIT))
    print("total steps: " + str(total))
    print("max steps: " + str(max_steps) + " (n = " + str(max_n) + ")")


if __name__ == "__main__":
    main()
