"""Reference 50-line Python implementation for collatz_max_chain.ltl."""


def collatz_steps(start: int) -> int:
    n = start
    steps = 0
    while n > 1:
        if n % 2 == 0:
            n = n // 2
        else:
            n = 3 * n + 1
        steps += 1
    return steps


def best_collatz_start(limit: int) -> int:
    best_n = 1
    best_steps = 0
    for i in range(1, limit + 1):
        s = collatz_steps(i)
        if s > best_steps:
            best_steps = s
            best_n = i
    return best_n


def collatz_checksum(limit: int) -> int:
    total = 0
    for i in range(1, limit + 1):
        total += collatz_steps(i)
    return total


def main() -> None:
    assert collatz_steps(1) == 0
    assert collatz_steps(27) == 111
    assert best_collatz_start(1000) == 871
    assert collatz_steps(871) == 178
    assert collatz_checksum(100) == 3142
    limit = 100000
    best_n = best_collatz_start(limit)
    best_s = collatz_steps(best_n)
    chk = collatz_checksum(limit)
    print(f"limit={limit} best={best_n} steps={best_s} checksum={chk}")


if __name__ == "__main__":
    main()
