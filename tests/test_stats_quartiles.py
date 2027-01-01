"""Regression #3492: quartiles must not reorder the caller's list."""
from pathlib import Path

import math

from lateralus_lang.compiler import Compiler, Target


def _load_stats():
    p = Path(__file__).parent.parent / "stdlib" / "stats.ltl"
    r = Compiler().compile_source(
        p.read_text(encoding="utf-8"),
        filename=str(p),
        target=Target.PYTHON,
    )
    assert r.ok, r.errors
    ns = {"__name__": "stats_probe", "math": math}
    exec(r.python_src, ns)
    return ns


def test_quartiles_does_not_mutate_input():
    ns = _load_stats()
    x = [4, 3, 2, 1]
    y = [2, 4, 6, 8]
    fit_before = ns["linear_regression"](x, y)

    q = ns["quartiles"](x)
    assert q == [1.75, 2.5, 3.25]

    # The caller's list must be unchanged.
    assert x == [4, 3, 2, 1], f"quartiles reordered x: {x}"
    # The fitted line must be identical before and after.
    assert ns["linear_regression"](x, y) == fit_before == [-2.0, 10.0]
