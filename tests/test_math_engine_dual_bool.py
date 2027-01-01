from lateralus_lang.math_engine import Dual, derivative, gradient


def test_dual_bool_uses_primal_value():
    assert not bool(Dual(0.0, 1.0))
    assert bool(Dual(2.0, 0.0))


def bill(x):
    excess = x - min(x, 100.0)
    return 0.9 * x if excess else x


def test_derivative_and_gradient_keep_zero_excess_branch():
    assert abs(derivative(bill, 50.0) - 1.0) < 1e-12
    assert abs(derivative(bill, 150.0) - 0.9) < 1e-12
    assert abs(gradient(lambda value: bill(value), [50.0])[0] - 1.0) < 1e-12
