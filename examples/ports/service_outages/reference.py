#!/usr/bin/env python3
"""Detect synthetic services with three consecutive failed health checks."""

SERVICES = 500
CHECKS = 12


def main() -> None:
    found = 0
    checksum = 0
    for service in range(1, SERVICES + 1):
        state = service * 2654435761 % 4294967296
        streak = 0
        longest = 0
        for _ in range(CHECKS):
            state = (state * 1103515245 + 12345) % 4294967296
            if state % 5 == 0:
                streak += 1
                longest = max(longest, streak)
            else:
                streak = 0
        if longest >= 3:
            found += 1
            checksum += service * 31 + longest
            print(service)
            print(longest)
    print(found)
    print(checksum)


if __name__ == "__main__":
    main()
