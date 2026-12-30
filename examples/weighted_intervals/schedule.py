"""Maximum pay for at most K non-overlapping jobs, sorted by finish time."""

from bisect import bisect_right


def best_pay(jobs: list[tuple[int, int, int]], limit: int) -> int:
    """Accept a job ending exactly when the next one starts."""
    ends = [finish for start, finish, pay in jobs]
    before = [
        bisect_right(ends, start, 0, i)
        for i, (start, finish, pay) in enumerate(jobs)
    ]

    # Each entry is the best pay over that prefix of the day.
    previous = [0] * (len(jobs) + 1)
    for _ in range(min(limit, len(jobs))):
        current = [0]
        for (_, _, pay), prefix in zip(jobs, before):
            take = pay + previous[prefix]
            current.append(max(current[-1], take))
        previous = current
    return previous[-1]


def make_day(seed: int, size: int = 24) -> list[tuple[int, int, int]]:
    """Generate overlapping jobs in finish order, with ties every third job."""
    jobs = []
    for i in range(size):
        seed = seed * 48271 % 2147483647
        finish = 18 + (2 * i // 3) * 3
        start = finish - 1 - seed % 18
        seed = seed * 48271 % 2147483647
        pay = 1 + seed % 100
        jobs.append((start, finish, pay))
    return jobs


def simulate(days: int) -> tuple[int, int]:
    """Return both total pay and a day-sensitive checksum."""
    total = 0
    checksum = 0
    for day in range(1, days + 1):
        value = best_pay(make_day(day), 1 + day % 8)
        total += value
        checksum += day * value
    return total, checksum


if __name__ == "__main__":
    print(*simulate(16384), sep="\n")
