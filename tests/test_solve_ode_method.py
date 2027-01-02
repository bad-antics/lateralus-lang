import pytest

from lateralus_lang.science import solve_ode


@pytest.mark.parametrize("method", ["RK4", "rk45", "eulerx", ""])
def test_rejects_unknown_method_before_first_callback(method):
    calls = []

    def rhs(t, y):
        calls.append((t, y))
        return -y

    with pytest.raises(ValueError, match="method must be"):
        solve_ode(rhs, 1.0, (0.0, 1.0), 10, method=method)

    assert calls == []
