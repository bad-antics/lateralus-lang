import math
from decimal import Decimal
from fractions import Fraction

from lateralus_lang.math_engine import median

def test_median_even_large_floats():
    # Values that would overflow when added directly
    assert median([1e308, 1e308]) == 1e308
    assert median([-1e308, -1e308]) == -1e308

def test_median_even_mixed_sign():
    # Mixed sign does not overflow, should behave normally
    assert median([-1e308, 1e308]) == 0.0

def test_median_even_decimal():
    d = Decimal('1e308')
    assert median([d, d]) == d

def test_median_even_fraction():
    assert median([Fraction(1, 2), Fraction(3, 2)]) == Fraction(1, 1)

def test_median_odd_length():
    assert median([1, 2, 3]) == 2

def test_median_subnormal():
    # Smallest positive subnormal double
    sub = 5e-324
    assert median([sub, sub]) == sub