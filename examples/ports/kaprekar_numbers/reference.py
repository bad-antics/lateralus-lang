def is_kaprekar(n: int) -> bool:
    if n == 1:
        return True
    sq = n * n
    divisor = 10
    while divisor <= sq:
        left = sq // divisor
        right = sq % divisor
        if right > 0 and left + right == n:
            return True
        divisor *= 10
    return False


def main() -> None:
    limit = 200000
    count = 0
    last = 0
    checksum = 0
    prime_mod = 1000000007
    n = 1
    while n <= limit:
        if is_kaprekar(n):
            count += 1
            last = n
            checksum = (checksum * 131 + n) % prime_mod
        n += 1
    print(count)
    print(last)
    print(checksum)


if __name__ == "__main__":
    main()
