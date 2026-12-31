import math
from pathlib import Path

import pytest

from lateralus_lang.compiler import Compiler, Target


def _compile_stats():
    path = Path("stdlib/stats.ltl")
    result = Compiler().compile_source(
        path.read_text(encoding="utf-8"), filename=str(path), target=Target.PYTHON
    )
    assert result.ok, result.errors
    namespace = {"__name__": "stats_probe", "math": math}
    exec(result.python_src, namespace)
    return namespace


def test_quartiles_does_not_reorder_regression_input():
    ns = _compile_stats()
    x = [4, 3, 2, 1]
    y = [2, 4, 6, 8]
    fit = ns["linear_regression"]

    assert fit(x, y) == [-2.0, 10.0]
    assert ns["quartiles"](x) == [1.75, 2.5, 3.25]
    assert x == [4, 3, 2, 1]
    assert fit(x, y) == [-2.0, 10.0]


def test_quartiles_matches_python_inclusive_quantiles():
    import statistics

    ns = _compile_stats()
    for length in range(2, 7):
        for value in (-1, 0, 1):
            values = [value] * length
            expected = statistics.quantiles(values, n=4, method="inclusive")
            assert ns["quartiles"](values) == pytest.approx(expected)
