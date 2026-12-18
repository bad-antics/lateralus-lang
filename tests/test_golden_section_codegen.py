"""
tests/test_golden_section_codegen.py — Regression tests for Python backend golden_section
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest

from lateralus_lang.compiler import Compiler, Target


def _compile_and_exec(src: str):
    res = Compiler().compile_source(src, target=Target.PYTHON, filename="<test>")
    assert res.ok, f"compilation failed: {res.errors}"
    ns = {"__name__": "lateralus_test_module"}
    exec(compile(res.python_src, "<test>", "exec"), ns)
    return ns


def _get_golden_section():
    ns = _compile_and_exec("let _dummy = 0")
    return ns["golden_section"]


class TestGoldenSectionCodegen:
    def test_standard_quadratic(self):
        gs = _get_golden_section()
        x = gs(lambda v: (v - 3.0) ** 2, 0.0, 10.0)
        assert x == pytest.approx(3.0, abs=1e-7)

    def test_reversed_bounds(self):
        gs = _get_golden_section()
        x = gs(lambda v: (v - 3.0) ** 2, 10.0, 0.0)
        assert x == pytest.approx(3.0, abs=1e-7)

    def test_terminates_at_ulp_stall_large_offset(self):
        """Previously hung forever because ulp(1e8) > default tol (1e-9)."""
        gs = _get_golden_section()
        x = gs(lambda v: (v - 1.0e8) ** 2, 1.0e8 - 1.0, 1.0e8 + 1.0)
        assert math.isfinite(x)
        assert x == pytest.approx(1.0e8, abs=1e-4)

    def test_terminates_when_tol_is_zero(self):
        """Previously hung forever when tol == 0."""
        gs = _get_golden_section()
        x = gs(lambda v: (v - 2.5) ** 2, 0.0, 5.0, 0.0)
        assert math.isfinite(x)
        assert x == pytest.approx(2.5, abs=1e-7)

    def test_wide_finite_interval_no_overflow(self):
        """Previously overflowed b - a to inf and produced nan."""
        gs = _get_golden_section()
        x = gs(lambda v: abs(v), -1.0e308, 1.0e308)
        assert math.isfinite(x)
        assert abs(x) < 1e-6

    def test_equal_large_bounds_no_midpoint_overflow(self):
        """Previously overflowed (a + b) / 2 to inf for [1e308, 1e308]."""
        gs = _get_golden_section()
        x = gs(lambda v: v, 1.0e308, 1.0e308)
        assert x == 1.0e308

    @pytest.mark.parametrize("bound", [1.6e308, -1.6e308, sys.float_info.max])
    def test_overflowing_width_with_off_center_minimum(self, bound):
        """Weighted endpoints avoid 2 * rp * half overflow on [-1.6e308, 1.6e308] and [-DBL_MAX, DBL_MAX]."""
        gs = _get_golden_section()

        def cost(v):
            assert math.isfinite(v)
            return abs(v / 1.0e308 - 1.0)

        x = gs(cost, -bound, bound)
        assert math.isfinite(x)
        assert x == pytest.approx(1.0e308, rel=1e-14)

    def test_invalid_inputs_raise_value_error(self):
        gs = _get_golden_section()
        with pytest.raises(ValueError, match="tol"):
            gs(lambda v: v * v, 0.0, 1.0, -1e-6)
        with pytest.raises(ValueError, match="tol"):
            gs(lambda v: v * v, 0.0, 1.0, float("nan"))
        with pytest.raises(ValueError, match="tol"):
            gs(lambda v: v * v, 0.0, 1.0, float("inf"))
        with pytest.raises(ValueError, match="tol"):
            gs(lambda v: v * v, 0.0, 1.0, float("-inf"))
        with pytest.raises(ValueError):
            gs(lambda v: v * v, float("-inf"), 1.0)
        with pytest.raises(ValueError):
            gs(lambda v: v * v, 0.0, float("nan"))
        with pytest.raises(ValueError):
            gs(lambda v: v * v, 0.0, 1.0, 1e-9, -1)

    def test_end_to_end_ltl_program(self, capsys):
        src = """
fn f(x) {
    let d = x - 100000000.0
    return d * d
}
fn g(x) {
    return abs(x)
}
fn main() {
    println(golden_section(f, 99999999.0, 100000001.0))
    println(golden_section(g, -1.0e308, 1.0e308))
    println(golden_section(g, 1.0e308, 1.0e308))
}
"""
        _compile_and_exec(src)
        lines = capsys.readouterr().out.strip().splitlines()
        assert len(lines) == 3
        assert float(lines[0]) == pytest.approx(1.0e8, abs=1e-4)
        assert abs(float(lines[1])) < 1e-6
        assert float(lines[2]) == 1.0e308
