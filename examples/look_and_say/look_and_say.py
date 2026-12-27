"""Look-and-say sequence generator.

Each term describes the runs in the previous term: 1, 11, 21, 1211, ...
"""
from itertools import groupby


def next_term(term):
    """Return the run-length description of a non-empty digit string."""
    if not term or not term.isdigit():
        raise ValueError("term must be a non-empty digit string")
    return "".join(str(len(list(run))) + digit for digit, run in groupby(term))


def sequence(start="1", count=8):
    """Return count terms beginning with start."""
    if count < 1:
        raise ValueError("count must be at least 1")
    if not start or not start.isdigit():
        raise ValueError("start must be a non-empty digit string")
    terms = [start]
    while len(terms) < count:
        terms.append(next_term(terms[-1]))
    return terms


if __name__ == "__main__":
    for term in sequence():
        print(term)
