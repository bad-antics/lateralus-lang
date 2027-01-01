"""
tests/test_merge_sort.py  -  merge_sort ordering tests
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.algorithms import merge_sort


class TestMergeSortLtOnly:
    """Regression tests for issue #2783: merge_sorted used `left[i] <= right[j]`,
    which raised TypeError for records that only define __lt__."""

    class Row:
        def __init__(self, rank):
            self.rank = rank
        def __lt__(self, other):
            return self.rank < other.rank

    def test_lt_only_records_sort(self):
        rows = [self.Row(2), self.Row(1), self.Row(1)]
        assert merge_sort(rows) == sorted(rows)

    def test_lt_only_ties_preserve_order(self):
        a, b, c = self.Row(1), self.Row(1), self.Row(2)
        out = merge_sort([a, c, b])
        assert out[0] is a and out[1] is b and out[2] is c

    def test_ints_still_sort(self):
        assert merge_sort([5, 3, 8, 1, 9, 2]) == [1, 2, 3, 5, 8, 9]

    def test_empty_and_single(self):
        assert merge_sort([]) == []
        assert merge_sort([7]) == [7]
