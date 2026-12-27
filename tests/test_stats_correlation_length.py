from pathlib import Path


SOURCE = Path(__file__).parents[1] / "stdlib" / "stats.ltl"


def test_correlation_checks_lengths_before_constant_fast_path():
    text = SOURCE.read_text(encoding="utf-8")
    start = text.index("pub fn correlation")
    end = text.index("pub fn linear_regression", start)
    body = text[start:end]

    assert body.index("if len(x) != len(y)") < body.index("let sx = stddev(x)")
