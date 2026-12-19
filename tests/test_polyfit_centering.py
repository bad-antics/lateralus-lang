"""Regression tests for #2368: polyfit must survive large x offsets.

The normal equations used to be built from raw x values, so a linear series on
Unix timestamps lost both the slope and the intercept.
"""
import contextlib
import io

from lateralus_lang.compiler import Compiler, Target


def python_src(src, filename="<test>"):
    result = Compiler().compile_source(src, target=Target.PYTHON, filename=filename)
    assert result.ok, f"compile failed: {[e.message for e in result.errors[:3]]}"
    return result.python_src


def run_ltl(src):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(python_src(src), {"__builtins__": __builtins__})
    return buf.getvalue()


class TestPolyfitCentering:
    def test_small_values_unchanged(self):
        out = run_ltl("fn main() {\n    println(polyfit([0, 1, 2], [1, 3, 5]))\n}")
        assert "[1.0, 2.0]" in out

    def test_unix_timestamp_slope_and_intercept(self):
        out = run_ltl(
            "fn main() {\n"
            "    println(polyfit([1767225600, 1767225601, 1767225602], [1, 3, 5]))\n"
            "}"
        )
        assert "[-3534451199.0, 2.0]" in out

    def test_quadratic_fit_still_exact(self):
        out = run_ltl(
            "fn main() {\n"
            "    println(polyfit([0, 1, 2, 3], [0, 1, 4, 9], 2))\n"
            "}"
        )
        coeffs = [float(v) for v in out.strip().strip("[]").split(",")]
        assert len(coeffs) == 3
        assert abs(coeffs[0]) < 1e-9
        assert abs(coeffs[1]) < 1e-9
        assert abs(coeffs[2] - 1.0) < 1e-9

    def test_empty_input_returns_empty(self):
        out = run_ltl("fn main() {\n    println(polyfit([], []))\n}")
        assert "[]" in out
