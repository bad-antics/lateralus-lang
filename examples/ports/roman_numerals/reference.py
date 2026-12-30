#!/usr/bin/env python3
"""Reference implementation for the Roman-numeral port example."""

VALUES = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
          (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
          (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))
SYMBOLS = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def encode(number: int) -> str:
    if number < 1 or number > 3999:
        return ""
    result = []
    for value, symbol in VALUES:
        count, number = divmod(number, value)
        result.append(symbol * count)
    return "".join(result)


def decode(numeral: str) -> int:
    total = 0
    for index, symbol in enumerate(numeral):
        value = SYMBOLS.get(symbol, 0)
        if value == 0:
            return 0
        if index + 1 < len(numeral) and value < SYMBOLS.get(numeral[index + 1], 0):
            total -= value
        else:
            total += value
    return total if encode(total) == numeral else 0


def main() -> None:
    vectors = (1, 4, 9, 42, 944, 1984, 3999)
    invalid = ("", "IIII", "VX", "IM", "MMMM", "ABC")
    print("vectors:")
    for number in vectors:
        numeral = encode(number)
        print(f"{number} -> {numeral} -> {decode(numeral)}")
    print(f"roundtrip: {all(decode(encode(n)) == n for n in range(1, 4000))}")
    print(f"invalid: {[decode(item) for item in invalid]}")


if __name__ == "__main__":
    main()
