"""Flag catalog markdowns of at least 30% without rounding a unit price."""

from collections.abc import Iterable, Iterator


def catalog(count: int, seed: int) -> Iterator[tuple[int, int]]:
    """Simulate a repeatable feed of old and proposed prices in cents."""
    state = seed
    for _ in range(count):
        state = state * 48271 % 2147483647
        old = state % 50000
        state = state * 48271 % 2147483647
        new = state % 60000
        yield old, new


def flagged(old: int, new: int) -> bool:
    """An old price of zero has no defined percentage change."""
    return old > 0 and new * 10 <= old * 7


def audit(rows: Iterable[tuple[int, int]]) -> tuple[int, int, int, int]:
    """Return count, combined markdown, largest markdown and its first row."""
    hits = 0
    total = 0
    largest = 0
    first = 0
    for index, (old, new) in enumerate(rows, start=1):
        if flagged(old, new):
            drop = old - new
            hits += 1
            total += drop
            if drop > largest:
                largest = drop
                first = index
    return hits, total, largest, first


def main() -> None:
    """Print one result per line for byte-wise comparison with native code.

    Use a fixed seed to keep all timed runs comparable.
    """
    row_count = 1_000_000
    seed = 12345
    results = audit(catalog(row_count, seed))
    for value in results:
        print(value)


if __name__ == "__main__":
    main()
