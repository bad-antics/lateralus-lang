"""Separate exact checks for the compiled solver and the Python reference."""

from collections.abc import Callable, Iterator

from schedule import best_pay, make_day


def by_start(jobs: list[tuple[int, int, int]], limit: int) -> int:
    """Solve backwards over integer time instead of indexing finish-sorted jobs.

    A path can either wait one tick or jump to a job's end and use a slot.
    Counting down the clock lets us read optimal future values directly.
    This validation routine is intended for small nonnegative timestamps.
    """
    stop = max((end for _, end, _ in jobs), default=0)
    leaving = [[] for _ in range(stop + 1)]
    for start, finish, value in jobs:
        if not 0 <= start < finish:
            raise ValueError("The clock check requires 0 <= start < finish")
        leaving[start].append((finish, value))
    table = [[0] * (limit + 1) for _ in range(stop + 1)]
    for t in range(stop - 1, -1, -1):
        row = table[t + 1].copy()
        for end, value in leaving[t]:
            later = table[end]
            for slots in range(1, limit + 1):
                earned = value + later[slots - 1]
                if earned > row[slots]:
                    row[slots] = earned
        table[t] = row
    return table[0][limit]


def check_day(day: int, observed: int) -> None:
    """Compare one full day with a separately computed optimum."""
    cap = 1 + day % 8
    jobs = make_day(day)
    expected = by_start(jobs[::-1], cap)
    python_pay = best_pay(jobs, cap)
    if observed != expected or python_pay != expected:
        raise ValueError(f"Day {day}, clock {expected}, Python {python_pay}, native {observed}")


# Each case runs from a zero limit through one more slot than there are jobs.
FIXTURES = [
    ("proposal", [(0, 1, 4), (1, 2, 4), (2, 3, 4), (0, 3, 9)]),
    ("all_overlap", [(1, 4, 7), (1, 4, 8), (1, 4, 8), (2, 5, 1)]),
    ("endpoints", [(0, 1, 6), (1, 2, 5), (2, 3, 4), (3, 4, 7)]),
    ("greedy_trap", [(2, 3, 6), (0, 6, 10), (3, 6, 6), (6, 7, 2)]),
    ("finish_ties", [(0, 2, 6), (2, 3, 5), (0, 3, 10), (3, 4, 5), (1, 4, 11)]),
    ("wide_pay", [(0, 2, 2_147_483_647), (2, 3, 2_147_483_647)]),
]


def fixture_source(solver: str) -> str:
    """Inject only the data for each fixture, retaining the search and DP."""
    prefix, first, rest = solver.partition("        state = state * 48271")
    _, last, suffix = rest.partition("        ends[i] = finish")
    if not first or not last:
        raise ValueError("The job generator has changed")
    functions, calls = [], []
    for name, jobs in FIXTURES:
        columns = []
        for column, values in zip(("times", "stops", "prices"), zip(*jobs)):
            columns.append(f"        let {column} = {list(values)}")
        columns.extend(["        let start = times[i]", "        let finish = stops[i]",
                        "        pay[i] = prices[i]"])
        text = prefix + "\n".join(columns) + "\n" + last + suffix
        functions.append(text.replace("fn best_pay(", f"fn {name}("))
        for k in range(len(jobs) + 2):
            calls.append(f"    let {name}_{k} = {name}(1, {len(jobs)}, {k})")
            calls.append(f"    println({name}_{k})")
    return "\n".join(functions + ["fn main() -> void {", *calls, "}\n"])


def check_fixtures(
    outputs: Iterator[int], oracle: Callable[[list[tuple[int, int, int]]], list[int]]
) -> int:
    """Check a fixed schedule at each limit and count all comparisons."""
    count = 0
    for name, jobs in FIXTURES:
        answers = oracle(jobs)
        if name == "proposal" and answers != [0, 9, 9, 12, 12, 12]:
            raise ValueError("The posted illustration changed")
        for k, expected in enumerate(answers):
            answers_k = (next(outputs), best_pay(jobs, k), by_start(jobs[::-1], k))
            if answers_k != (expected,) * 3:
                raise ValueError(f"{name}, k={k}, expected {expected}, got {answers_k}")
            count += 1
    if next(outputs, None) is not None:
        raise ValueError("Unexpected trailing fixture results")
    return count
