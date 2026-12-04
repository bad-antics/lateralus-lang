"""Validate deterministic synthetic identifiers with the Luhn checksum.

Numeric input domain: 0 through 9_999_999_999_999 (at most 13 digits).
The workload contains no real account or payment-card identifiers.
"""

COUNT = 300_000
MAX_IDENTIFIER = 9_999_999_999_999


def digit_sum(number: int, double_digit: bool) -> int:
    """Sum decimal digits, doubling alternate digits from the right."""
    total = 0
    while number > 0:
        digit = number % 10
        if double_digit:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
        number //= 10
        double_digit = not double_digit
    return total


def valid(number: int) -> bool:
    """Return whether an in-domain numeric identifier has a valid checksum."""
    return 0 <= number <= MAX_IDENTIFIER and digit_sum(number, False) % 10 == 0


def check_digit(payload: int) -> int:
    """Compute the appended check digit for an in-domain payload."""
    return (10 - digit_sum(payload, True) % 10) % 10


def main() -> None:
    """Emit vector results and a reproducible batch summary."""
    for number in (0, 18, 19, 1230, 1231, 79927398713, 79927398714):
        print(f"{number}:{int(valid(number))}")
    state, accepted, rejected, checksum = 42, 0, 0, 0
    for _ in range(COUNT):
        state = (1664525 * state + 1013904223) % 4294967296
        payload = 100000000000 + state
        digit = check_digit(payload)
        identifier = payload * 10 + digit
        corrupted = payload * 10 + (digit + 1) % 10
        accepted += int(valid(identifier))
        rejected += int(not valid(corrupted))
        checksum += identifier % 1000003
    print(f"count:{COUNT}")
    print(f"accepted:{accepted}")
    print(f"rejected:{rejected}")
    print(f"checksum:{checksum}")
    print(f"state:{state}")


if __name__ == "__main__":
    main()
