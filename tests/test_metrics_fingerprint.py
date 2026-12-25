"""Regression tests for stdlib/metrics.ltl label fingerprint collisions."""
from __future__ import annotations

import pathlib

from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _compile_metrics() -> str:
    src = (ROOT / "stdlib" / "metrics.ltl").read_text(encoding="utf-8")
    result = Compiler().compile_source(
        src, filename="stdlib/metrics.ltl", target=Target.PYTHON
    )
    assert result.ok, (
        "stdlib/metrics.ltl failed to compile: "
        f"{[e.message for e in result.errors[:5]]}"
    )
    return result.python_src


def _metrics_namespace() -> dict:
    ns: dict = {"__name__": "metrics_under_test"}
    exec(compile(_compile_metrics(), "metrics.py", "exec"), ns)
    return ns


def test_metrics_module_compiles():
    python_src = _compile_metrics()
    compile(python_src, "metrics.py", "exec")


def test_fingerprint_separates_issue_label_pair():
    fp = _metrics_namespace()["fingerprint"]
    first = {"a": "x,b=y", "b": "z"}
    second = {"a": "x", "b": "y,b=z"}

    assert fp(first) != fp(second)
    assert fp(first) != ""
    assert fp(second) != ""
    assert fp(first) == fp(dict(first))
    assert fp(second) == fp(dict(second))


def test_fingerprint_separates_other_delimiter_ambiguities():
    fp = _metrics_namespace()["fingerprint"]
    pairs = [
        ({"a": "x,b=y"}, {"a": "x", "b": "y"}),
        ({"k": "v,k2=v2"}, {"k": "v", "k2": "v2"}),
        ({"a": "1:b=2", "b": "c"}, {"a": "1", "b": "b=2,c"}),
        ({"a": "x;1:y", "b": "z"}, {"a": "x", "b": "1:y;b=z"}),
    ]
    for left, right in pairs:
        assert fp(left) != fp(right)

    assert isinstance(fp({}), str)
    assert fp({}) != fp({"a": ""})
    assert fp({"a": ""}) != fp({"": "x"})


def test_two_label_sets_create_two_series_with_separate_counts():
    ns = _metrics_namespace()
    reg = ns["new_registry"]()
    ns["register_counter"](reg, "plays_total", "track plays")

    first = {"a": "x,b=y", "b": "z"}
    second = {"a": "x", "b": "y,b=z"}
    ns["inc"](reg, "plays_total", first, 1.0)
    ns["inc"](reg, "plays_total", second, 2.0)

    series = reg["families"]["plays_total"]["series"]
    assert len(series) == 2

    fp = ns["fingerprint"]
    assert fp(first) in series
    assert fp(second) in series
    first_series = series[fp(first)]
    second_series = series[fp(second)]
    assert first_series is not second_series
    assert first_series["labels"] == first
    assert second_series["labels"] == second
    assert first_series["value"] == 1.0
    assert second_series["value"] == 2.0

    ns["inc"](reg, "plays_total", first, 1.0)
    assert first_series["value"] == 2.0
    assert second_series["value"] == 2.0


def test_render_prometheus_keeps_plain_label_format():
    ns = _metrics_namespace()
    reg = ns["new_registry"]()
    ns["register_counter"](reg, "plays_total", "track plays")
    first = {"a": "x,b=y", "b": "z"}
    second = {"a": "x", "b": "y,b=z"}
    ns["inc"](reg, "plays_total", first, 1.0)
    ns["inc"](reg, "plays_total", second, 2.0)

    text = ns["render_prometheus"](reg)
    lines = text.splitlines()
    assert "# HELP plays_total track plays" in lines
    assert "# TYPE plays_total counter" in lines
    assert 'plays_total{a="x,b=y",b="z"} 1.0' in lines
    assert 'plays_total{a="x",b="y,b=z"} 2.0' in lines
    fp = ns["fingerprint"]
    assert fp(first) not in text
    assert fp(second) not in text
    assert ns["labels_fmt"](first) == '{a="x,b=y",b="z"}'
    assert ns["labels_fmt"]({}) == ""


def test_label_order_canonicalization_preserved():
    ns = _metrics_namespace()
    fp = ns["fingerprint"]
    reversed_order = {"b": "z", "a": "x"}
    sorted_order = {"a": "x", "b": "z"}
    assert fp(reversed_order) == fp(sorted_order)

    reg = ns["new_registry"]()
    ns["register_counter"](reg, "events_total", "events")
    ns["inc"](reg, "events_total", reversed_order, 1.0)
    ns["inc"](reg, "events_total", sorted_order, 2.0)
    series = reg["families"]["events_total"]["series"]
    assert len(series) == 1
    assert next(iter(series.values()))["value"] == 3.0


def test_non_string_label_values_and_existing_metrics_behavior():
    ns = _metrics_namespace()
    fp = ns["fingerprint"]
    assert fp({"n": 1}) != fp({"n": 2})
    assert fp({"n": 1}) == fp({"n": "1"})

    reg = ns["new_registry"]()
    ns["register_counter"](reg, "counter_a", "counter help")
    ns["inc"](reg, "counter_a", {}, 1.5)
    ns["inc"](reg, "counter_a", {}, 2.5)
    ns["register_gauge"](reg, "gauge_a", "gauge help")
    ns["set_value"](reg, "gauge_a", {"room": 1}, 5.0)
    ns["set_value"](reg, "gauge_a", {"room": 2}, 6.0)
    ns["set_value"](reg, "gauge_a", {"room": 1}, 7.0)
    lines = ns["render_prometheus"](reg).splitlines()
    assert "counter_a 4.0" in lines
    assert 'gauge_a{room="1"} 7.0' in lines
    assert 'gauge_a{room="2"} 6.0' in lines

    hist = ns["new_registry"]()
    ns["register_histogram"](hist, "lat", "latency", [0.1, 0.5, 1.0])
    ns["observe"](hist, "lat", {}, 0.05)
    ns["observe"](hist, "lat", {}, 0.7)
    hlines = ns["render_prometheus"](hist).splitlines()
    assert 'lat_bucket{le="0.1"} 1' in hlines
    assert 'lat_bucket{le="0.5"} 1' in hlines
    assert 'lat_bucket{le="1.0"} 2' in hlines
    assert 'lat_bucket{le="+Inf"} 2' in hlines
    assert "lat_sum 0.75" in hlines
    assert "lat_count 2" in hlines
