import pytest
from lateralus_lang.math_engine import Matrix

def test_from_flat_correct():
    m = Matrix.from_flat([10, 20], rows=1, cols=2)
    assert m.shape == (1, 2)
    assert m.to_list() == [[10, 20]]

def test_from_flat_excess_values():
    with pytest.raises(ValueError):
        Matrix.from_flat([10, 20, 30], rows=1, cols=2)

def test_from_flat_insufficient_values():
    with pytest.raises(ValueError):
        Matrix.from_flat([10], rows=1, cols=2)