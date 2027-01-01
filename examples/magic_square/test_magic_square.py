from magic_square import is_magic, magic_constant, magic_square

assert magic_square(1) == [[1]]
assert magic_square(3) == [[8, 1, 6], [3, 5, 7], [4, 9, 2]]
for n in (1, 3, 5, 7, 9, 15):
    square = magic_square(n)
    assert is_magic(square)
    assert sorted(v for row in square for v in row) == list(range(1, n * n + 1))
    assert sum(square[0]) == magic_constant(n)
assert not is_magic([[1, 2], [3, 4]])
for bad in (0, 2, 4, -3):
    try:
        magic_square(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(bad)
print("all magic-square checks passed")
