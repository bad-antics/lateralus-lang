"""Regression coverage for O2 multiplication-by-zero reduction."""

import math

import pytest

from lateralus_lang.optimizer import apply_strength_reduction


@pytest.mark.parametrize(
    "left, right",
    [
        (float("inf"), 0),
        (0, float("nan")),
        (-3.0, 0),
        (0.0, 7),
    ],
)
def test_float_multiplication_by_zero_is_not_reduced(left, right):
    assert apply_strength_reduction("*", left, right) is None


def test_integer_multiplication_by_zero_is_still_reduced():
    assert apply_strength_reduction("*", 7, 0) == ("const", 0, None)


def test_float_zero_keeps_nan_behavior_when_not_reduced():
    left, right = 0.0, float("nan")
    assert math.isnan(left * right)
    assert apply_strength_reduction("*", left, right) is None
