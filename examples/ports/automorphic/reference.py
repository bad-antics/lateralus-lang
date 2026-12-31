def is_automorphic(n: int) -> bool:
    sq = n * n
    modulus = 10
    while modulus <= n:
        modulus *= 10
    return (sq % modulus) == n


def run(limit: int) -> tuple[int, int, int]:
    count = 0
    last = 0
    checksum = 0
    prime_mod = 1000000007
    n = 1
    while n <= limit:
        if is_automorphic(n):
            count += 1
            last = n
            checksum = (checksum * 131 + n) % prime_mod
        n += 1
    return count, last, checksum


if __name__ == "__main__":
    c, last, cs = run(200000)
    print(c)
    print(last)
    print(cs)
