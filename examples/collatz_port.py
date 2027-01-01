def collatz_length(n: int) -> int:
    steps = 0
    cur = n
    while cur != 1:
        if cur % 2 == 0:
            cur = cur // 2
        else:
            cur = 3 * cur + 1
        steps += 1
    return steps


def find_longest(limit: int) -> tuple[int, int]:
    best_num = 1
    best_len = 0
    n = 1
    while n <= limit:
        length = collatz_length(n)
        if length > best_len:
            best_len = length
            best_num = n
        n += 1
    return best_num, best_len


def checksum_lengths(limit: int) -> int:
    total = 0
    n = 1
    while n <= limit:
        total += collatz_length(n)
        n += 50
    return total


def main() -> None:
    limit = 200000
    best_num, best_len = find_longest(limit)
    checksum = checksum_lengths(limit)
    print(best_num)
    print(best_len)
    print(checksum)


if __name__ == "__main__":
    main()
