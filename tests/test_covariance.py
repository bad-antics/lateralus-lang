"""Regression tests for the covariance overflow (issue #2067)."""
import math

import pytest

from lateralus_lang.math_engine import covariance


def test_large_equal_samples_do_not_overflow():
    s = 2.0 ** 511
    x = [s, -s, s, -s]
    value = covariance(x, x)
    assert math.isfinite(value)
    assert value == pytest.approx(5.992310449541053e307, rel=1e-12)


def test_large_opposite_samples_are_negative():
    s = 2.0 ** 511
    x = [s, -s, s, -s]
    value = covariance(x, [-v for v in x])
    assert math.isfinite(value)
    assert value == pytest.approx(-5.992310449541053e307, rel=1e-12)


def test_cancellation_with_overflowing_products_is_zero():
    t = 2.0 ** 512
    assert covariance([t, -t, t, -t], [t, t, -t, -t]) == 0.0


def test_regular_values_are_unchanged():
    assert covariance([1, 2, 3], [2, 4, 6]) == pytest.approx(2.0)
    assert covariance([1, 2, 3], [6, 4, 2]) == pytest.approx(-2.0)


def test_length_mismatch_and_short_input_raise():
    with pytest.raises(ValueError):
        covariance([1, 2], [1])
    with pytest.raises(ValueError):
        covariance([1], [2])
