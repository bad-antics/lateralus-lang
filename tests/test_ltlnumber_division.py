import pytest
from decimal import Decimal
from lateralus_lang.math_engine import LTLNumber

def test_true_division_preserves_integer_precision():
    # 2**53 + 1 cannot be represented exactly as a float
    n = 2**53 + 1
    result = LTLNumber(n) / LTLNumber(1)
    assert isinstance(result.value, Decimal)
    assert result.value == Decimal(n)

def test_true_division_large_integer():
    big = 10**400
    result = LTLNumber(big) / LTLNumber(1)
    assert isinstance(result.value, Decimal)
    assert result.value == Decimal(big)

def test_true_division_by_zero():
    with pytest.raises(ZeroDivisionError):
        _ = LTLNumber(1) / LTLNumber(0)