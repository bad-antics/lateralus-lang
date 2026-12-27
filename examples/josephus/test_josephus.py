from josephus import elimination_order, survivor

assert elimination_order(7, 3) == [3, 6, 2, 7, 5, 1, 4]
assert survivor(7, 3) == 4
assert elimination_order(1, 5) == [1]
assert elimination_order(5, 1) == [1, 2, 3, 4, 5]
for n in range(1, 30):
    for k in (1, 2, 3, 7):
        order = elimination_order(n, k)
        assert sorted(order) == list(range(1, n + 1))
        assert order[-1] == survivor(n, k)
for bad in ((0, 1), (5, 0)):
    try:
        elimination_order(*bad)
    except ValueError:
        pass
    else:
        raise AssertionError(bad)
print("all Josephus checks passed")
