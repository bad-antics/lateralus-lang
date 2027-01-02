import math
from lateralus_lang.math_engine import Vector


def test_vector_dot_cancelling_overflow_returns_finite_residual():
    for e in (511, 512):
        s = 2.0**e
        x = Vector([s, s, 3.0])
        y = Vector([s, -s, 2.0])
        assert x.dot(y) == 6.0
        assert y.dot(x) == 6.0


def test_vector_dot_preserves_nan_and_genuine_overflow():
    assert math.isnan(Vector([float("nan"), 1.0]).dot(Vector([1.0, 1.0])))
    big = 2.0**600
    assert math.isinf(Vector([big, big]).dot(Vector([big, big])))
