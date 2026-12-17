"""Maximum revenue from start-ordered requests for two identical rooms."""

import sys
from bisect import bisect_left


def max_revenue(bookings: list[tuple[int, int, int]]) -> int:
    """Return the maximum fee sum with at most two simultaneous bookings."""
    n = len(bookings)
    starts = [start for start, _, _ in bookings]
    best = [[0] * (n + 1) for _ in range(n + 1)]
    for i in reversed(range(n)):
        _, end, fee = bookings[i]
        next_free = bisect_left(starts, end, i + 1)
        for j in range(i, n + 1):
            # The second room must also move past the request under consideration.
            other = max(i + 1, j)
            first, second = (next_free, other) if next_free <= other else (other, next_free)
            best[i][j] = max(best[i + 1][other], fee + best[first][second])
    return best[0][0]


def read_bookings(data: bytes) -> list[tuple[int, int, int]]:
    """Read count followed by start, end, fee triples in nondecreasing start order."""
    fields = data.split()
    if not fields or not all(field.isdigit() for field in fields):
        raise ValueError("expected unsigned decimal integers")
    n, *values = (int(field.lstrip(b"0") or b"0") for field in fields)
    if n > 1024 or len(values) != 3 * n:
        raise ValueError("expected 0 to 1024 bookings and three integers per booking")
    bookings = []
    fields_iter = iter(values)
    for start, end, fee in zip(fields_iter, fields_iter, fields_iter):
        if not start < end <= 1_000_000_000 or fee > 1_000_000_000:
            raise ValueError("invalid booking interval or fee")
        if bookings and start < bookings[-1][0]:
            raise ValueError("bookings must be ordered by start time")
        bookings.append((start, end, fee))
    return bookings


if __name__ == "__main__":
    try:
        print(max_revenue(read_bookings(sys.stdin.buffer.read())))
    except ValueError as error:
        sys.exit(str(error))
