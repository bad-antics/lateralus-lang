import pytest

from lateralus_lang.math_engine import simpson_integrate, trapezoidal_integrate


@pytest.mark.parametrize("integrate", [trapezoidal_integrate, simpson_integrate])
@pytest.mark.parametrize("n", [-2, -1, 0])
def test_nonpositive_subdivision_count_is_rejected_before_evaluating(integrate, n):
    def integrand(_):
        pytest.fail("the integrand must not be called for invalid subdivision counts")

    with pytest.raises(ValueError, match="n must be positive"):
        integrate(integrand, 0, 1, n)
