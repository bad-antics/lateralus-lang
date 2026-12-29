"""Reference Python implementation for Fibonacci numbers (mod 1e9+7)."""


MOD = 1000000007


def fib(n: int) -> int:
    a, b = 0, 1
    i = 0
    while i < n:
        t = a + b
        if t >= MOD:
            t -= MOD
        a = b
        b = t
        i += 1
    return a


def fib_sum(n: int) -> int:
    total = 0
    i = 0
    while i <= n:
        total += fib(i)
        if total >= MOD:
            total -= MOD
        i += 1
    return total


def main() -> None:
    assert fib(0) == 0
    assert fib(1) == 1
    assert fib(10) == 55
    assert fib(100) == 687995182
    assert fib(1000) == 517691607
    n = 1000000
    f = fib(n)
    s = fib_sum(1000)
    print(n)
    print(f)
    print(s)


if __name__ == "__main__":
    main()
