"""
Tests for lateralus_lang.algorithms module
"""
import pytest
from lateralus_lang.algorithms import find_min_index, find_max_index


class TestFindMinMaxIndex:
    """Tests for find_min_index and find_max_index functions"""

    def test_find_min_index_empty_list(self):
        """Regression test: empty list should return 0, not -1"""
        assert find_min_index([]) == 0

    def test_find_max_index_empty_list(self):
        """Regression test: empty list should return 0, not -1"""
        assert find_max_index([]) == 0

    def test_find_min_index_single_element(self):
        """Single element list should return index 0"""
        assert find_min_index([42]) == 0

    def test_find_max_index_single_element(self):
        """Single element list should return index 0"""
        assert find_max_index([42]) == 0

    def test_find_min_index_multiple_elements(self):
        """Should return index of minimum element"""
        assert find_min_index([2, 1]) == 1
        assert find_min_index([5, 3, 8, 1, 9]) == 3
        assert find_min_index([10, 20, 30]) == 0

    def test_find_max_index_multiple_elements(self):
        """Should return index of maximum element"""
        assert find_max_index([2, 1]) == 0
        assert find_max_index([5, 3, 8, 1, 9]) == 4
        assert find_max_index([10, 20, 30]) == 2

    def test_find_min_index_with_duplicates(self):
        """Should return first occurrence of minimum"""
        assert find_min_index([1, 2, 1, 3]) == 0

    def test_find_max_index_with_duplicates(self):
        """Should return first occurrence of maximum"""
        assert find_max_index([3, 5, 3, 5]) == 1

    def test_find_min_index_negative_numbers(self):
        """Should handle negative numbers correctly"""
        assert find_min_index([-5, -2, -10, -1]) == 2

    def test_find_max_index_negative_numbers(self):
        """Should handle negative numbers correctly"""
        assert find_max_index([-5, -2, -10, -1]) == 3
