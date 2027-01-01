from look_and_say import next_term, sequence

assert sequence(count=8) == ["1", "11", "21", "1211", "111221", "312211", "13112221", "1113213211"]
assert next_term("111222") == "3132"
assert sequence("22", 3) == ["22", "22", "22"]
assert sequence("123", 1) == ["123"]
for bad in ("", "12a"):
    try:
        next_term(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(bad)
print("all look-and-say checks passed")
