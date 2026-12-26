def optimize(s, q1, q2, q3, q4):
    best = None
    for a in range(1, s - 2):
        n1 = (q1 + a - 1) // a
        for b in range(1, s - a - 1):
            n2 = max(n1, (q2 + b - 1) // b)
            for c in range(1, s - a - b):
                d = s - a - b - c
                sheets = max(
                    n2,
                    (q3 + c - 1) // c,
                    (q4 + d - 1) // d,
                )
                overrun = max(
                    sheets * a - q1,
                    sheets * b - q2,
                    sheets * c - q3,
                    sheets * d - q4,
                )
                candidate = (sheets, overrun, a, b, c, d)
                if best is None or candidate < best:
                    best = candidate
    return best


def main():
    cases = (
        (100, 24000, 25000, 26000, 25000),
        (96, 31000, 28000, 34000, 750),
        (135, 1009, 2003, 3001, 4001),
        (4, 480, 720, 960, 600),
        (66, 16000, 16000, 16000, 16000),
    )
    for case in cases:
        print(*optimize(*case), sep="\n")


if __name__ == "__main__":
    main()

