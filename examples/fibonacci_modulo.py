"""Iterative Fibonacci modulo 1e9+7 and prefix sum with pinned test vectors."""

MOD = 1_000_000_007


def fib_mod(n: int) -> int:
    """Return F(n) mod 1_000_000_007 iteratively."""
    if n <= 0:
        return 0
    if n == 1:
        return 1
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, (a + b) % MOD
    return b


def fib_prefix_sum_mod(n: int) -> int:
    """Return (F(0) + F(1) + ... + F(n)) mod 1_000_000_007 iteratively."""
    if n <= 0:
        return 0
    if n == 1:
        return 1
    a, b, total = 0, 1, 1
    for _ in range(2, n + 1):
        a, b = b, (a + b) % MOD
        total = (total + b) % MOD
    return total


def main() -> None:
    assert fib_mod(0) == 0
    assert fib_mod(1) == 1
    assert fib_mod(10) == 55
    assert fib_mod(50) == 586268941
    assert fib_mod(100) == 687995182
    assert fib_prefix_sum_mod(0) == 0
    assert fib_prefix_sum_mod(1) == 1
    assert fib_prefix_sum_mod(10) == 143
    assert fib_prefix_sum_mod(50) == 951279874
    assert fib_prefix_sum_mod(100) == 470199268
    print("fib_mod(100000):", fib_mod(100000))
    print("prefix_sum(100000):", fib_prefix_sum_mod(100000))


if __name__ == "__main__":
    main()
