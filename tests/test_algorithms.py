"""
tests/test_algorithms.py — regression tests for lateralus_lang/algorithms.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestQuickSortOrderingEquivalence:
    """#2323: distinct records tied on a sort key must not be dropped."""

    class Row:
        def __init__(self, name, score):
            self.name = name
            self.score = score

        def __lt__(self, other):
            return self.score < other.score

    def test_tied_records_all_survive(self):
        from lateralus_lang.algorithms import quick_sort
        rows = [self.Row("A", 7), self.Row("B", 7), self.Row("C", 2)]
        out = quick_sort(list(rows))
        assert sorted(r.name for r in out) == ["A", "B", "C"]
        assert [r.score for r in out] == [2, 7, 7]

    def test_plain_integers_still_sorted(self):
        from lateralus_lang.algorithms import quick_sort
        assert quick_sort([3, 1, 2, 1, 5, 3]) == [1, 1, 2, 3, 3, 5]

    def test_all_equal_keys(self):
        from lateralus_lang.algorithms import quick_sort
        rows = [self.Row(x, 4) for x in ("W", "X", "Y", "Z")]
        out = quick_sort(list(rows))
        assert sorted(r.name for r in out) == ["W", "X", "Y", "Z"]
