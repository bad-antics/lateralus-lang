"""Regression tests for stats.min_max_normalize (#2433).

The range guard used ``r < 1e-12``, so distinct values whose range was
below the cutoff (e.g. [0.0, 5e-13]) were rejected as "constant data" --
and rescaling the same pair (e.g. to [0.0, 1e-12]) changed whether
normalization succeeded. The guard now rejects only a truly zero range,
so distinct endpoints always normalize to [0.0, 1.0] while constant
input still raises.
"""
import contextlib
import io
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).parent.parent


def run_stats(call: str) -> str:
    """Compile stdlib/stats.ltl plus one call and return captured stdout."""
    src = (ROOT / "stdlib" / "stats.ltl").read_text(encoding="utf-8")
    src += f"\nprintln({call})\n"
    r = Compiler().compile_source(src, target=Target.PYTHON, filename="stats_probe.ltl")
    assert r.ok, f"Compile failed: {r.errors}"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(r.python_src, {"__builtins__": __builtins__})
    return buf.getvalue().strip()


def test_tiny_range_normalizes():
    assert run_stats("min_max_normalize([0.0, 5e-13])") == "[0.0, 1.0]"


def test_range_at_old_cutoff_normalizes():
    assert run_stats("min_max_normalize([0.0, 1e-12])") == "[0.0, 1.0]"


def test_ordinary_range_unchanged():
    assert run_stats("min_max_normalize([1.0, 2.0, 3.0])") == "[0.0, 0.5, 1.0]"


def test_constant_data_still_raises():
    import pytest

    with pytest.raises(ValueError, match="constant data"):
        run_stats("min_max_normalize([2.0, 2.0, 2.0])")


def test_singleton_still_raises():
    import pytest

    with pytest.raises(ValueError, match="constant data"):
        run_stats("min_max_normalize([7.0])")
