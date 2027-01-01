"""
tests/test_bench_json_finite.py — bench JSON must stay valid when a rate is unmeasurable (#3352)

When both timer reads land on the same tick the total is zero and the rate is
infinite; `round(inf, 1)` is still inf and the JSON writer emits the bare
token `Infinity`, which strict JSON consumers reject. The report should keep
the elapsed time and iteration count and emit `null` for a non-finite rate.
"""
import io
import json
import os
import runpy
from contextlib import redirect_stdout
from unittest.mock import patch

bench = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(__file__)), "lateralus_lang", "bench.py"))


def _run(side_effects):
    def single(n):
        suite = bench["BenchmarkSuite"]("single")
        suite.add(bench["run_benchmark"]("noop", lambda: None, iterations=n, warmup=0))
        return suite

    out = io.StringIO()
    with patch.dict(bench["SUITES"], {"single": single}), redirect_stdout(out):
        with patch.object(bench["time"], "perf_counter", side_effect=side_effects):
            bench["run_all_benchmarks"](iterations=1, suites=["single"], output_json=True)
    return out.getvalue()


def _strict_parse(text):
    def reject(token):
        raise ValueError(f"non-JSON token: {token}")
    return json.loads(text, parse_constant=reject)


class TestBenchJsonFinite:
    def test_zero_elapsed_emits_null_rate_and_parses(self):
        data = _strict_parse(_run([1.0, 1.0]))  # raises if the report contains Infinity
        row = data["single"]["benchmarks"][0]
        assert row["ops_per_sec"] is None
        assert row["iterations"] == 1

    def test_finite_rate_unchanged(self):
        data = _strict_parse(_run([1.0, 1.125]))
        row = data["single"]["benchmarks"][0]
        # 1 op in 0.125s == 8.0 ops/s
        assert row["ops_per_sec"] == 8.0
