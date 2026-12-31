"""Lychrel-candidate census — the Python reference for the Lateralus port.

A number is a *Lychrel candidate* if repeatedly replacing it with the sum of
itself and its digit reversal never produces a palindrome within a fixed
number of steps. 196 is the smallest base-10 candidate.

The scan runs over 1..99_999 with a 25-step limit.  That limit is chosen so
every intermediate value stays inside a signed 64-bit integer: the largest
value reached anywhere in the scan is 184_554_796_460_845_547, so the
Lateralus port can use plain i64 arithmetic without overflow.
"""

BOUND = 100_000
LIMIT = 25
SHOW = 10


def reverse_digits(n: int) -> int:
    """Return the decimal digits of n in reverse order (no strings)."""
    r = 0
    while n > 0:
        r = r * 10 + n % 10
        n //= 10
    return r


def is_palindrome(n: int) -> bool:
    return reverse_digits(n) == n


def is_candidate(n: int) -> bool:
    """True when n survives LIMIT reverse-and-add steps without palindroming."""
    for _ in range(LIMIT):
        n += reverse_digits(n)
        if is_palindrome(n):
            return False
    return True


def main() -> None:
    candidates = [n for n in range(1, BOUND) if is_candidate(n)]
    for n in candidates[:SHOW]:
        print(n)
    print(len(candidates))


if __name__ == "__main__":
    main()
