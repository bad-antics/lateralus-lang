import pytest

from lateralus_lang.science import solve_ode_system


@pytest.mark.parametrize("stage", [1, 2, 3, 4])
@pytest.mark.parametrize("actual", [1, 3])
def test_rk4_validates_every_derivative(stage, actual):
    calls = 0

    def derivative(t, state):
        nonlocal calls
        calls += 1
        return [0.0] * (actual if calls == stage else len(state))

    with pytest.raises(ValueError, match=rf"stage {stage}: expected 2 derivatives, got {actual}"):
        solve_ode_system(derivative, [4.0, 6.0], (0.0, 1.0), 1)

    assert calls == stage
