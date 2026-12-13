"""Offline range-sum queries over a bounded integer array — Python reference.

Builds a prefix-sum array once, then answers half-open range queries
[l, r) in O(1) each via prefix[r] - prefix[l].
"""
import sys


def build_prefix_sums(values: list[int]) -> list[int]:
    """Return prefix[0..n] where prefix[i] is the sum of values[0:i]."""
    prefix = [0]
    total = 0
    for v in values:
        total += v
        prefix.append(total)
    return prefix


def is_valid_range(n: int, l: int, r: int) -> bool:
    """A half-open range [l, r) is valid iff 0 <= l <= r <= n."""
    return l >= 0 and r >= l and r <= n


def range_sum(prefix: list[int], l: int, r: int) -> int:
    """Sum of values[l:r]. Caller must check is_valid_range first."""
    return prefix[r] - prefix[l]


def generate_values(n: int) -> list[int]:
    """Deterministic pseudo-random values in [-1000, 1000]."""
    return [((i * 37 + 11) % 2001) - 1000 for i in range(n)]


def generate_query(i: int, n: int) -> tuple[int, int]:
    """Deterministic (l, r) pair; every 7th query is deliberately invalid."""
    a = (i * 13) % (n + 1)
    b = (i * 29 + 5) % (n + 1)
    l, r = (a, b) if a <= b else (b, a)
    if i % 7 == 0:
        l, r = r, l
    return l, r


def run_workload(n: int, q: int) -> tuple[int, int]:
    """Return (checksum of valid query sums, count of invalid queries)."""
    prefix = build_prefix_sums(generate_values(n))
    checksum = 0
    errors = 0
    for i in range(q):
        l, r = generate_query(i, n)
        if is_valid_range(n, l, r):
            checksum += range_sum(prefix, l, r)
        else:
            errors += 1
    return checksum, errors


def demo() -> None:
    """Reproduce the worked example from the bounty issue."""
    prefix = build_prefix_sums([-3, 7, 0, 5, -2])
    print("range[0,5)=" + str(range_sum(prefix, 0, 5)))
    print("range[1,4)=" + str(range_sum(prefix, 1, 4)))
    print("range[2,2)=" + str(range_sum(prefix, 2, 2)))
    print("range[4,5)=" + str(range_sum(prefix, 4, 5)))
    empty_prefix = build_prefix_sums([])
    print("empty[0,0)=" + str(range_sum(empty_prefix, 0, 0)))
    print("repeated=" + str(range_sum(prefix, 0, 5)) + "," + str(range_sum(prefix, 0, 5)))
    print("invalid(-1,2)=" + str(is_valid_range(5, -1, 2)))
    print("invalid(3,2)=" + str(is_valid_range(5, 3, 2)))
    print("invalid(0,6)=" + str(is_valid_range(5, 0, 6)))


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] == "demo":
        demo()
        return
    n = int(args[0]) if len(args) > 0 else 2000
    q = int(args[1]) if len(args) > 1 else 5000
    checksum, errors = run_workload(n, q)
    print(f"n={n} q={q} checksum={checksum} errors={errors}")


if __name__ == "__main__":
    main()
