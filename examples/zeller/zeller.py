"""Weekday calculator using Zeller's congruence (Gregorian calendar)."""

DAYS = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def is_leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def weekday(year, month, day):
    """Return the English weekday name for a Gregorian date."""
    if year < 1:
        raise ValueError("year must be positive")
    if not 1 <= month <= 12:
        raise ValueError("month must be in 1..12")
    limit = MONTH_DAYS[month - 1] + (1 if month == 2 and is_leap(year) else 0)
    if not 1 <= day <= limit:
        raise ValueError("day out of range for month")
    m, y = month, year
    if m < 3:
        m += 12
        y -= 1
    k, j = y % 100, y // 100
    h = (day + (13 * (m + 1)) // 5 + k + k // 4 + j // 4 + 5 * j) % 7
    return DAYS[h]


if __name__ == "__main__":
    print(weekday(2026, 12, 27))
