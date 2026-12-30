"""Sainte-Laguë seat allocations for every three-party split of 100 votes.

>>> allocate((60, 25, 15), 7)
[4, 2, 1]
>>> allocate((3, 1, 0), 2)
[2, 0, 0]
"""

from collections.abc import Iterator


def allocate(votes: tuple[int, ...], seats: int) -> list[int]:
    """Award seats in quotient order, resolving ties in input order.

    Only the winner's divisor changes, so derive it from the current seat count.
    """
    if seats < 0:
        raise ValueError("seat count must be nonnegative")
    if not votes or min(votes) < 0 or not any(votes):
        raise ValueError("expected nonnegative votes with a positive total")

    won = [0] * len(votes)
    for _ in range(seats):
        best = 0
        for party in range(1, len(votes)):
            # Compare votes / (2 * won + 1) without rounding either quotient.
            left = votes[party] * (2 * won[best] + 1)
            right = votes[best] * (2 * won[party] + 1)
            if left > right:
                best = party
        won[best] += 1
    return won


def profiles(total: int) -> Iterator[tuple[int, int, int]]:
    """Yield each ordered split once, including parties with no votes."""
    for a in range(total + 1):
        for b in range(total - a + 1):
            yield a, b, total - a - b


def main() -> None:
    """Print one count per party, in groups of three."""
    for seats in (7, 120):
        for votes in profiles(100):
            print(*allocate(votes, seats), sep="\n")


if __name__ == "__main__":
    main()
