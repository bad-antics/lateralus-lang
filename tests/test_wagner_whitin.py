"""Regression tests for the Wagner–Whitin bounty example."""

from itertools import product
from pathlib import Path

import pytest

from examples.wagner_whitin import minimum_cost

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("demand", "holding_cost", "expected"),
    [([1, 0, 2], 1.0, 12.0), ([1, 0, 2], 3.0, 16.0), ([0, 0, 0], 3.0, 0.0)],
)
def test_pinned_bounty_vectors(demand, holding_cost, expected):
    assert minimum_cost(demand, setup_cost=8.0, holding_cost=holding_cost) == expected


def test_rejects_negative_inputs():
    with pytest.raises(ValueError):
        minimum_cost([1, -1], setup_cost=8.0, holding_cost=1.0)


def test_large_finite_setup_cost_is_not_treated_as_infinity():
    assert minimum_cost([1], setup_cost=1e101, holding_cost=0.0) == 1e101


def _brute_force(demand: list[int], setup_cost: float, holding_cost: float) -> float:
    """Enumerate every order placement for short inputs as a test oracle."""
    n = len(demand)
    best = float("inf")
    for mask in range(1 << n):
        inventory = 0
        cost = 0.0
        feasible = True
        for day in range(n):
            if mask & (1 << day):
                next_order = next(
                    (next_day for next_day in range(day + 1, n) if mask & (1 << next_day)),
                    n,
                )
                inventory += sum(demand[day:next_order])
                cost += setup_cost
            inventory -= demand[day]
            if inventory < 0:
                feasible = False
                break
            cost += inventory * holding_cost
        if feasible and inventory == 0:
            best = min(best, cost)
    return best


@pytest.mark.parametrize("demand", [list(values) for size in range(5) for values in product(range(3), repeat=size)])
@pytest.mark.parametrize("holding_cost", [0.0, 0.5, 3.0])
def test_matches_exhaustive_order_placements(demand, holding_cost):
    assert minimum_cost(demand, setup_cost=2.0, holding_cost=holding_cost) == pytest.approx(
        _brute_force(demand, setup_cost=2.0, holding_cost=holding_cost)
    )


def test_lateralus_port_compiles_and_matches_pinned_vectors():
    from lateralus_lang.compiler import Compiler, Target

    source = (ROOT / "examples" / "wagner_whitin.ltl").read_text(encoding="utf-8")
    source = source.removesuffix("main()\n")
    source += """
fn verify_pinned_vectors() {
    assert_eq(minimum_cost([1, 0, 2], 8.0, 1.0), 12.0)
    assert_eq(minimum_cost([1, 0, 2], 8.0, 3.0), 16.0)
    assert_eq(minimum_cost([0, 0, 0], 8.0, 3.0), 0.0)
}
verify_pinned_vectors()
"""
    result = Compiler().run_source(source, filename="wagner_whitin_test.ltl", target=Target.PYTHON)
    assert result.ok, result.errors


def test_lateralus_port_transpiles_to_native_c():
    from lateralus_lang.compiler import Compiler, Target

    result = Compiler().compile_file(str(ROOT / "examples" / "wagner_whitin.ltl"), target=Target.C)
    assert result.ok, result.errors
    assert result.c_src is not None
    assert "static double minimum_cost(ltl_list_t* demand" in result.c_src
    assert "ltl_list_repeat(" in result.c_src
    assert "ltl_unbox_int(demand->items[day])" in result.c_src
    assert "ltl_unbox_float(best->items[n])" in result.c_src


def test_lateralus_handles_setup_cost_above_old_sentinel():
    from lateralus_lang.compiler import Compiler, Target

    source = (ROOT / "examples" / "wagner_whitin.ltl").read_text(encoding="utf-8")
    source = source.removesuffix("main()\n")
    source += "assert_eq(minimum_cost([1], 1e101, 0.0), 1e101)\n"
    result = Compiler().run_source(source, filename="large_setup.ltl", target=Target.PYTHON)
    assert result.ok, result.errors
