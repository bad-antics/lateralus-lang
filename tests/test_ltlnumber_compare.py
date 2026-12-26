"""Regression tests for Decimal/float comparison consistency (#2890)."""
from decimal import Decimal

from lateralus_lang.math_engine import LTLNumber


def test_decimal_above_float_compares_greater_and_subtracts_positive():
    x = LTLNumber("0.100000000000000001")
    for y in (0.1, LTLNumber(0.1)):
        assert (x < y) is False
        assert (x > y) is True
        assert x - y == Decimal("1E-18")


def test_float_against_decimal_is_symmetric():
    x = LTLNumber("0.100000000000000001")
    assert (0.1 < x) is True
    assert (0.1 > x) is False
    assert (0.1 <= x) is True
    assert (0.1 >= x) is False


def test_equal_decimal_and_float_remain_equal():
    d = LTLNumber(Decimal("0.5"))
    assert d == 0.5
    assert d <= 0.5 and d >= 0.5
    assert LTLNumber(0.5) == Decimal("0.5")
    assert LTLNumber(Decimal("0.5")) == LTLNumber(0.5)


def test_plain_numeric_comparisons_unchanged():
    assert LTLNumber(1) < 2
    assert LTLNumber(2.5) > 2
    assert LTLNumber(3) == 3.0
    assert LTLNumber("2") <= 2
    assert LTLNumber(4) >= Decimal("4.0")
