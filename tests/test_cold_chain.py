"""Tests for the cold-chain temperature excursion summary reference."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks" / "reference"))

from cold_chain import benchmark_readings, digest, summarize_excursions  # noqa: E402


class ColdChainTests(unittest.TestCase):
    def test_issue_example(self):
        readings = [(0, 4), (1, 9), (2, 10), (3, 8)]
        self.assertEqual(summarize_excursions(readings, 2, 8), [[1, 2, 2, 2, 0]])

    def test_inclusive_bounds_and_both_sides(self):
        readings = [(0, 2), (1, 8), (2, 1), (3, 9), (4, 5)]
        self.assertEqual(summarize_excursions(readings, 2, 8), [[2, 3, 2, 1, 0]])

    def test_gap_splits_breach(self):
        readings = [(0, 9), (1, 10), (3, 11)]
        self.assertEqual(summarize_excursions(readings, 2, 8),
                         [[0, 1, 2, 2, 0], [3, 3, 1, 3, 1]])

    def test_unfinished_interval(self):
        readings = [(0, 1), (1, 0), (2, 1)]
        self.assertEqual(summarize_excursions(readings, 2, 8), [[0, 2, 3, 2, 1]])

    def test_empty_and_all_safe(self):
        self.assertEqual(summarize_excursions([], 2, 8), [])
        self.assertEqual(summarize_excursions([(0, 2), (1, 8), (5, 5)], 2, 8), [])

    def test_custom_step(self):
        readings = [(0, 10), (2, 11), (6, 9)]
        self.assertEqual(summarize_excursions(readings, 2, 8, 2),
                         [[0, 2, 4, 3, 0], [6, 6, 2, 1, 1]])

    def test_single_open_breach(self):
        self.assertEqual(summarize_excursions([(5, 10)], 2, 8), [[5, 5, 1, 2, 1]])

    def test_long_breach_and_peak_tracking(self):
        readings = [(0, 7), (1, 9), (2, 12), (3, 13), (4, 8), (5, 11)]
        self.assertEqual(summarize_excursions(readings, 2, 8),
                         [[1, 3, 3, 5, 0], [5, 5, 1, 3, 1]])

    def test_pinned_digests_match_lateralus_tests(self):
        cases = [
            ([(0, 4), (1, 9), (2, 10), (3, 8)], 2, 8, 1, 299030687),
            ([(0, 2), (1, 8), (2, 1), (3, 9), (4, 5)], 2, 8, 1, 595778568),
            ([(0, 9), (1, 10), (3, 11)], 2, 8, 1, 812906964),
            ([(0, 1), (1, 0), (2, 1)], 2, 8, 1, 4547928),
            ([(0, 2), (1, 8), (2, 5)], 2, 8, 1, 0),
            ([(0, 10), (2, 11), (6, 9)], 2, 8, 2, 712704362),
            ([(5, 10)], 2, 8, 1, 483757477),
            ([], 2, 8, 1, 0),
        ]
        for readings, low, high, step, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(digest(summarize_excursions(readings, low, high, step)),
                                 expected)

    def test_benchmark_shape(self):
        readings = benchmark_readings(1000)
        self.assertEqual(len(readings), 1000)
        self.assertEqual(readings[0][0], 0)
        self.assertEqual(readings[257][0], 258)
        self.assertEqual(summarize_excursions(readings, 2, 8, 1),
                         summarize_excursions(readings, 2, 8, 1))


if __name__ == "__main__":
    unittest.main()
