"""
tests/test_bench_json.py — Regression tests for bench JSON serialization (#3352)
"""
import io
import json
import runpy
from contextlib import redirect_stdout
from unittest.mock import patch


def _load_bench():
    return runpy.run_path("lateralus_lang/bench.py")


def _run_single(bench, ticks):
    def single(n):
        suite = bench["BenchmarkSuite"]("single")
        suite.add(bench["run_benchmark"]("noop", lambda: None, iterations=n, warmup=0))
        return suite

    out = io.StringIO()
    with patch.dict(bench["SUITES"], {"single": single}), redirect_stdout(out):
        with patch.object(bench["time"], "perf_counter", side_effect=ticks):
            bench["run_all_benchmarks"](iterations=1, suites=["single"], output_json=True)
    return out.getvalue()


def test_bench_json_zero_elapsed_emits_null_rate():
    """Both timer reads on the same tick must produce strict JSON, not Infinity."""
    bench = _load_bench()
    text = _run_single(bench, [1.0, 1.0])

    def reject(token):
        raise ValueError(f"non-JSON token: {token}")

    data = json.loads(text, parse_constant=reject)
    item = data["single"]["benchmarks"][0]
    assert item["ops_per_sec"] is None
    assert item["iterations"] == 1
    assert item["total_time_ms"] == 0.0


def test_bench_json_finite_rate_unchanged():
    bench = _load_bench()
    text = _run_single(bench, [1.0, 1.125])
    data = json.loads(text)
    assert data["single"]["benchmarks"][0]["ops_per_sec"] == 8.0
