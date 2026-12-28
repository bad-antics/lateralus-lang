import pytest

from lateralus_lang.math_engine import linear_regression


@pytest.mark.parametrize("scale", [2.0**1021, -(2.0**1021)])
def test_linear_regression_avoids_intermediate_intercept_overflow(scale):
    result = linear_regression([4.0, 5.0], [2 * scale, 4 * scale])
    assert result == (2 * scale, -6 * scale)


@pytest.mark.parametrize("scale", [2.0**1021, -(2.0**1021)])
def test_linear_regression_avoids_mean_and_intercept_overflow(scale):
    # Both sum(y) = 10 * scale and slope * mean(x) = 9 * scale overflow.
    result = linear_regression([4.0, 5.0], [4 * scale, 6 * scale])
    assert result == (2 * scale, -4 * scale)
