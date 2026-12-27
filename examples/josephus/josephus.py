"""Josephus problem: elimination order and survivor.

People are numbered from 1. Counting starts with the current person as 1,
so every k-th person is eliminated until one survivor remains.
"""


def elimination_order(n, k):
    """Return the order in which people 1..n are eliminated."""
    if n < 1:
        raise ValueError("n must be at least 1")
    if k < 1:
        raise ValueError("k must be at least 1")
    people = list(range(1, n + 1))
    order = []
    index = 0
    while people:
        index = (index + k - 1) % len(people)
        order.append(people.pop(index))
    return order


def survivor(n, k):
    """Return the 1-based survivor using the Josephus recurrence."""
    if n < 1:
        raise ValueError("n must be at least 1")
    if k < 1:
        raise ValueError("k must be at least 1")
    result = 0
    for size in range(2, n + 1):
        result = (result + k) % size
    return result + 1


if __name__ == "__main__":
    order = elimination_order(7, 3)
    print("Elimination order:", order)
    print("Survivor:", survivor(7, 3))
