"""Regression checks for stdlib.stats on the Python target."""

from pathlib import Path

from lateralus_lang.compiler import Compiler, Target


def test_median_uses_integer_indices() -> None:
    """Exercise both branches of the compiled library and preserve fractional medians."""
    path = Path(__file__).resolve().parents[1] / "stdlib" / "stats.ltl"
    result = Compiler().compile_source(
        path.read_text(encoding="utf-8"), filename="stdlib/stats.ltl", target=Target.PYTHON
    )
    assert result.ok, result.errors
    namespace = {"__name__": "stats_test"}
    exec(result.python_src, namespace)
    median = namespace["median"]
    assert median([9]) == 9
    assert median([8, 2, 3]) == 3
    assert median([9, 2]) == 5.5
    assert median([1.25, 1.0, -2, 9.75]) == 1.125
