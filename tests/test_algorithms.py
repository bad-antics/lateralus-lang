"""
tests/test_algorithms.py  -  algorithms helper parity tests
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.algorithms import find_min_index, find_max_index


class TestMinMaxIndexEmpty:
    """Regression tests for issue #2791: find_min_index/find_max_index
    returned -1 for empty lists while stdlib/algorithms.ltl returns 0."""

    def test_find_min_index_empty(self):
        assert find_min_index([]) == 0

    def test_find_max_index_empty(self):
        assert find_max_index([]) == 0

    def test_find_min_index_nonempty(self):
        assert find_min_index([2, 1]) == 1

    def test_find_max_index_nonempty(self):
        assert find_max_index([2, 1]) == 0

    def test_find_min_index_all_equal(self):
        assert find_min_index([5, 5, 5]) == 0

    def test_find_max_index_all_equal(self):
        assert find_max_index([5, 5, 5]) == 0

    def test_find_min_index_negative(self):
        assert find_min_index([3, -1, 2]) == 1

    def test_find_max_index_negative(self):
        assert find_max_index([3, -1, 2]) == 0
