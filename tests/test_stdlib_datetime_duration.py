"""
tests/test_stdlib_datetime_duration.py ─  stdlib.datetime duration regression (#3087)
duration_from_seconds used ordinary '/' (float division) for the hour and
minute quotients, so an integer duration came back with fractional hours and
minutes. It must decompose to whole-unit integer fields.

The real stdlib/datetime.ltl cannot be compiled standalone (a pre-existing
parser quirk, #275, on `return {map}` in a top-level fn), so this test
extracts the function's field computation from the stdlib source and runs it
through a list-returning harness (which parses), then asserts the fields are
integers with the expected values.
"""
import math
import re
from pathlib import Path

import pytest

from lateralus_lang.compiler import Compiler, Target

STATS = Path(__file__).parent.parent / "stdlib" / "datetime.ltl"


def _duration_fields(total: int) -> list:
    """Extract the h/m/s computation of duration_from_seconds from the real
    stdlib source and run it, returning [h, m, s]."""
    src = STATS.read_text(encoding="utf-8")
    m = re.search(r"pub fn duration_from_seconds\(total: int\)\s*->\s*map\s*\{(.*?)\n\}",
                  src, re.DOTALL)
    assert m, "duration_from_seconds not found in stdlib/datetime.ltl"
    body = m.group(1)
    # Drop the `return {...}` line; we build our own list-returning harness.
    body = re.sub(r"\s*return\s*\{.*?\}", "", body, flags=re.DOTALL)
    harness = "fn f(total: int) {\n" + body + "    return [h, m, s]\n}\n"
    result = Compiler().compile_source(harness, filename="duration_probe.ltl", target=Target.PYTHON)
    assert result.ok, result.errors
    ns = {"__name__": "duration_probe", "math": math}
    exec(result.python_src, ns)
    return ns["f"](total)


class TestDurationFromSeconds:
    def test_3661_is_whole_units(self):
        # #3087 — 3661s must decompose to 1h 1m 1s, all integers.
        h, m, s = _duration_fields(3661)
        assert (h, m, s) == (1, 1, 1)
        assert all(isinstance(x, int) for x in (h, m, s))

    def test_exact_hour(self):
        h, m, s = _duration_fields(7200)
        assert (h, m, s) == (2, 0, 0)
        assert all(isinstance(x, int) for x in (h, m, s))

    def test_zero(self):
        h, m, s = _duration_fields(0)
        assert (h, m, s) == (0, 0, 0)
        assert all(isinstance(x, int) for x in (h, m, s))

    def test_sub_hour(self):
        h, m, s = _duration_fields(125)
        assert (h, m, s) == (0, 2, 5)
        assert all(isinstance(x, int) for x in (h, m, s))
