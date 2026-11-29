import pytest
from lateralus_lang.math_engine import Matrix

def test_from_flat_invalid_dimensions():
    with pytest.raises(ValueError):
        Matrix.from_flat([1, 2, 3], 0, 2)
    with pytest.raises(ValueError):
        Matrix.from_flat([1, 2, 3], 2, 0)

def test_from_flat_length_mismatch():
    with pytest.raises(ValueError):
        Matrix.from_flat([1, 2], 2, 2)  # too few elements
    with pytest.raises(ValueError):
        Matrix.from_flat([1, 2, 3, 4, 5], 2, 2)  # too many elements