#!/usr/bin/env python3
"""Collatz (3n+1) total-steps sum reference implementation.

For every n in 1..LIMIT, follows the Collatz sequence down to 1 and
counts the steps. Reports the limit, numbers processed, total steps,
and the max step count with the n that produced it.

Reference for examples/collatz_port.ltl.
"""


def collatz_steps(n: int) -> int:
    steps = 0
    current = n
    while current > 1:
        if current % 2 == 0:
            current //= 2
        else:
            current = 3 * current + 1
        steps += 1
    return steps


def main() -> None:
    limit = 100000
    total_steps = 0
    max_steps = 0
    max_n = 1

    for n in range(1, limit + 1):
        s = collatz_steps(n)
        total_steps += s
        if s > max_steps:
            max_steps = s
            max_n = n

    print(f"Limit: {limit}")
    print(f"Numbers processed: {limit}")
    print(f"Total steps: {total_steps}")
    print(f"Max steps: {max_steps} (at n = {max_n})")


if __name__ == "__main__":
    main()
