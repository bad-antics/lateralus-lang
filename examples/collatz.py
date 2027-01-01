"""Collatz stopping-time explorer (original Python program).

For every starting value below LIMIT, walk the Collatz sequence
(n -> n/2 if even, 3n+1 if odd) until reaching 1, tracking the
longest stopping time, the largest value reached, and the total
number of steps across all starting values. A memo table caches
stopping times for values below LIMIT.
"""

LIMIT = 200000


def stopping_time(n, memo):
    steps = 0
    peak = n
    while n != 1:
        if n < LIMIT and memo[n] >= 0:
            steps += memo[n]
            break
        if n % 2 == 0:
            n //= 2
        else:
            n = 3 * n + 1
        if n > peak:
            peak = n
        steps += 1
    return steps, peak


def main():
    memo = [-1] * LIMIT
    memo[1] = 0
    best_start = 1
    best_steps = 0
    overall_peak = 1
    total_steps = 0
    for start in range(2, LIMIT):
        steps, peak = stopping_time(start, memo)
        memo[start] = steps
        total_steps += steps
        if steps > best_steps:
            best_steps = steps
            best_start = start
        if peak > overall_peak:
            overall_peak = peak
    print(best_start)
    print(best_steps)
    print(overall_peak)
    print(total_steps)


if __name__ == "__main__":
    main()
