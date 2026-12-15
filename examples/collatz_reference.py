#!/usr/bin/env python3
"""Collatz (3n + 1) total-steps sum — Python reference.

For every n in 1..LIMIT, follow the Collatz sequence down to 1 and
count the steps. Report the limit, the number of values processed,
the total step count across all values, and the largest single
step count together with the n that produced it.

Reference for the Lateralus port in examples/collatz_port.ltl;
both programs must print identical output at LIMIT = 100000.
"""

LIMIT = 100000


def collatz_steps(n):
    steps = 0
    while n > 1:
        if n % 2 == 0:
            n //= 2
        else:
            n = 3 * n + 1
        steps += 1
    return steps


def main():
    total_steps = 0
    max_steps = 0
    max_n = 0
    for n in range(1, LIMIT + 1):
        steps = collatz_steps(n)
        total_steps += steps
        if steps > max_steps:
            max_steps = steps
            max_n = n
    print(f"Limit: {LIMIT}")
    print(f"Numbers processed: {LIMIT}")
    print(f"Total steps: {total_steps}")
    print(f"Max steps: {max_steps} (at n = {max_n})")


if __name__ == "__main__":
    main()
