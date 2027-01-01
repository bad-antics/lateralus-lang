"""
tests/test_daily_temperatures.py — Tests for daily_temperatures algorithm
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from lateralus_lang.algorithms import daily_temperatures


class TestDailyTemperatures:
    """Test the daily_temperatures function."""

    def test_basic_example(self):
        """Test the example from the issue: [18, 18, 16, 21, 20] -> [3, 2, 1, 0, 0]"""
        temps = [18, 18, 16, 21, 20]
        result = daily_temperatures(temps)
        assert result == [3, 2, 1, 0, 0]

    def test_all_increasing(self):
        """Each day is warmer than the previous."""
        temps = [10, 20, 30, 40, 50]
        result = daily_temperatures(temps)
        assert result == [1, 1, 1, 1, 0]

    def test_all_decreasing(self):
        """No day is warmer than any previous day."""
        temps = [50, 40, 30, 20, 10]
        result = daily_temperatures(temps)
        assert result == [0, 0, 0, 0, 0]

    def test_all_same(self):
        """All temperatures are the same."""
        temps = [25, 25, 25, 25]
        result = daily_temperatures(temps)
        assert result == [0, 0, 0, 0]

    def test_single_element(self):
        """Single temperature."""
        temps = [30]
        result = daily_temperatures(temps)
        assert result == [0]

    def test_empty_list(self):
        """Empty list."""
        temps = []
        result = daily_temperatures(temps)
        assert result == []

    def test_two_elements_warmer(self):
        """Second element is warmer."""
        temps = [20, 25]
        result = daily_temperatures(temps)
        assert result == [1, 0]

    def test_two_elements_colder(self):
        """Second element is colder."""
        temps = [25, 20]
        result = daily_temperatures(temps)
        assert result == [0, 0]

    def test_complex_pattern(self):
        """Complex temperature pattern."""
        temps = [73, 74, 75, 71, 69, 72, 76, 73]
        result = daily_temperatures(temps)
        assert result == [1, 1, 4, 2, 1, 1, 0, 0]

    def test_leetcode_example(self):
        """Classic LeetCode daily temperatures example."""
        temps = [30, 40, 50, 60]
        result = daily_temperatures(temps)
        assert result == [1, 1, 1, 0]

    def test_another_leetcode_example(self):
        """Another LeetCode example."""
        temps = [30, 60, 90]
        result = daily_temperatures(temps)
        assert result == [1, 1, 0]

    def test_negative_temperatures(self):
        """Negative temperatures (cold weather)."""
        temps = [-10, -5, 0, 5, 10]
        result = daily_temperatures(temps)
        assert result == [1, 1, 1, 1, 0]

    def test_mixed_positive_negative(self):
        """Mixed positive and negative temperatures."""
        temps = [-5, 0, -3, 2, -1]
        result = daily_temperatures(temps)
        assert result == [1, 2, 1, 0, 0]
