from zeller import weekday

assert weekday(2026, 12, 27) == "Sunday"
assert weekday(2000, 1, 1) == "Saturday"
assert weekday(2024, 2, 29) == "Thursday"
assert weekday(2000, 2, 29) == "Tuesday"
assert weekday(1900, 3, 1) == "Thursday"
for bad in ((2023, 2, 29), (2026, 13, 1), (2026, 4, 31), (0, 1, 1)):
    try:
        weekday(*bad)
    except ValueError:
        pass
    else:
        raise AssertionError(bad)
print("all Zeller checks passed")
