from lateralus_lang.algorithms import merge_sort
class LessThanOnly:
    def __init__(self, value):
        self.value = value
    def __lt__(self, other):
        return self.value < other.value
def test_merge_sort_accepts_values_with_only_lt():
    rows = [LessThanOnly(2), LessThanOnly(1), LessThanOnly(1)]
    result = merge_sort(rows)
    assert [row.value for row in result] == [1, 1, 2]
    assert result[0] is rows[1]
    assert result[1] is rows[2]
def test_merge_sort_preserves_equal_value_order():
    first = LessThanOnly(1)
    second = LessThanOnly(1)
    result = merge_sort([LessThanOnly(0), first, second])
    assert result[1:] == [first, second]
