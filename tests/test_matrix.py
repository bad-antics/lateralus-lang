import pytest
from lateralus_lang.math_engine import Matrix

def test_from_flat_validation():
    with pytest.raises(ValueError):
        Matrix.from_flat([1,2,3], 0, 2)
    with pytest.raises(ValueError):
        Matrix.from_flat([1,2,3], 2, 0)
    with pytest.raises(ValueError):
        Matrix.from_flat([1,2], 2, 2)
    with pytest.raises(ValueError):
        Matrix.from_flat([1,2,3,4,5], 2, 2)
import pytest
from lateralus_lang.math_engine import Matrix

def test_from_flat_validation():
    with pytest.raises(ValueError):
        Matrix.from_flat([1,2,3], 0, 2)
    with pytest.raises(ValueError):
        Matrix.from_flat([1,2,3], 2, 0)
    with pytest.raises(ValueError):
        Matrix.from_flat([1,2], 2, 2)
    with pytest.raises(ValueError):
        Matrix.from_flat([1,2,3,4,5], 2, 2)
