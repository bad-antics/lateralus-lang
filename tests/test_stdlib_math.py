"""
tests/test_stdlib_math.py — stdlib/math.ltl regressions (#2258 lerp endpoints,
#2273 radians/degrees overflow)
"""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def _math_ns():
    from lateralus_lang.compiler import Compiler, Target
    source = (Path(__file__).parent.parent / "stdlib" / "math.ltl").read_text()
    result = Compiler().compile_source(source, filename="math", target=Target.PYTHON)
    assert result.ok, result.errors
    ns = {"__name__": "mathltl"}
    exec(result.python_src, ns)
    return ns


class TestLerpEndpoints:
    def test_exact_endpoints_survive_large_magnitudes(self):
        ns = _math_ns()
        assert ns["lerp"](10000000000000000.0, 1.0, 1.0) == 1.0
        assert ns["lerp"](10000000000000000.0, 1.0, 0.0) == 1e16

    def test_midpoint_unchanged(self):
        ns = _math_ns()
        assert ns["lerp"](8.0, 2.0, 0.5) == 5.0


class TestRadiansDegreesFinite:
    def test_large_angles_finite_and_exact(self):
        ns = _math_ns()
        r = ns["radians"](1e308)
        d = ns["degrees"](1e306)
        assert math.isfinite(r) and math.isfinite(d)
        assert abs(r - 1.7453292519943295e306) < 1e292
        assert abs(d - 5.729577951308232e307) < 1e294

    def test_normal_values_unchanged(self):
        ns = _math_ns()
        assert ns["radians"](180.0) == 3.141592653589793
        assert ns["degrees"](ns["PI"]) == 180.0
