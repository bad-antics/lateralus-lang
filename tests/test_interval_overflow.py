"""Regression tests for issue #3397: Interval multiplication after overflow."""
from __future__ import annotations

from sys import float_info

from lateralus_lang.math_engine import Interval


def test_zero_factor_after_overflow_contains_zero():
    M = float_info.max
    x = Interval(-M, 1.0)
    twice = Interval.exact(2.0)
    for factor in (Interval.exact(0.0), Interval(0.0, 0.25)):
        left = (x * twice) * factor
        right = x * (twice * factor)
        assert left.contains(0.0)
        assert right.contains(0.0)


def test_exact_zero_product_is_zero_interval():
    M = float_info.max
    x = Interval(-M, 1.0)
    result = (x * Interval.exact(2.0)) * Interval.exact(0.0)
    assert result.lo == 0.0
    assert result.hi == 0.0


def test_normal_multiplication_unchanged():
    assert (Interval(-2.0, 3.0) * Interval(-4.0, 5.0)).lo == -12.0
    assert (Interval(-2.0, 3.0) * Interval(-4.0, 5.0)).hi == 15.0
    assert (Interval(0.0, 3.0) * Interval(-4.0, 5.0)).lo == -12.0
    assert (Interval(0.0, 3.0) * Interval(-4.0, 5.0)).hi == 15.0
