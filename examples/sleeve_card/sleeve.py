"""Plan flat-knit sleeves, starting with a right-side row. SPDX-License-Identifier: MIT"""

from collections.abc import Iterator


def changes(start: int, target: int, rows: int) -> int:
    """Return the number of paired changes, or -1 for an impossible sleeve."""
    if min(start, target) < 2 or rows < 0:
        return -1
    difference = abs(target - start)
    pairs, leftover = divmod(difference, 2)
    if leftover or pairs > (rows + 1) // 2:
        return -1
    return pairs


def change_row(index: int, pairs: int, rows: int) -> int:
    """Center change index (zero based) in its section of the eligible rows."""
    slots = (rows + 1) // 2
    slot = (2 * index + 1) * slots // (2 * pairs)
    return 2 * slot + 1


def schedule(start: int, target: int, rows: int) -> Iterator[int]:
    """Yield the change count and then alternating row and live stitch numbers."""
    pairs = changes(start, target, rows)
    yield pairs
    if pairs <= 0:
        return
    delta = 2 if target > start else -2
    for index in range(pairs):
        yield change_row(index, pairs, rows)
        yield start + delta * (index + 1)


def print_card(start: int, target: int, rows: int) -> None:
    """Write a compact card with alternating row and stitch lines.
    Zero means knit straight. A negative count means revise the pattern.
    """
    for value in schedule(start, target, rows):
        print(value)


def main() -> None:
    """Work one example from cuff to upper arm."""
    print_card(38, 46, 20)


if __name__ == "__main__":
    main()
