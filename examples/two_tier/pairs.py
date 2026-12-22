"""Can two groups get their requested numbers of distinct partners?

An edge represents a mutual pairing. Within-group pairs are allowed.
Enumerate each nonconstant two-tier degree sequence once, high tier first.
"""

from itertools import combinations


def feasible(n: int, size: int, high: int, low: int) -> bool:
    """Apply the Erdős–Gallai inequalities without expanding the degrees."""
    if not (0 < size < n and 0 <= low < high < n):
        return False
    if (size * high + (n - size) * low) % 2:
        return False

    for k in range(1, n + 1):
        # The first k people can each pair with at most k-1 insiders.
        heads = min(k, size)
        demand = heads * high + (k - heads) * low
        capacity = k * (k - 1)
        # Each outsider can meet at most k insiders.
        capacity += (size - heads) * min(k, high)
        capacity += (n - size - (k - heads)) * min(k, low)
        if demand > capacity:
            return False
    return True


def count(n: int) -> int:
    """Count feasible profiles, not distinct graph realizations."""
    return sum(
        feasible(n, size, high, low)
        for size in range(1, n)
        for low, high in combinations(range(n), 2)
    )


def main() -> None:
    # A star works. Two people asking for everyone cannot leave isolates.
    assert feasible(4, 1, 3, 1)
    assert not feasible(4, 2, 3, 0)
    assert not feasible(4, 1, 3, 0)

    for n in (6, 16, 32, 64):
        print(count(n))


if __name__ == "__main__":
    main()
