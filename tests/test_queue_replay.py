"""Tests for the finite-buffer queue replay port and its benchmark evidence."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import statistics
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
QDIR = ROOT / "benchmarks" / "queue_replay"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


trace_gen = _load("qr_trace_gen", QDIR / "trace" / "generate_trace.py")
qr = _load("qr_reference", QDIR / "python" / "queue_replay.py")
compare = _load("qr_compare", QDIR / "run_compare.py")


def _service_before_admission(batches, capacity, service):
    qlen = 0
    served = 0
    dropped = 0
    waiting = 0
    for arrivals in batches:
        take = min(service, qlen)
        served += take
        qlen -= take
        admitted = min(arrivals, capacity - qlen)
        dropped += arrivals - admitted
        qlen += admitted
        waiting += qlen
    return served, dropped, waiting, qlen


def test_fixed_sample_exact_primary_and_independent():
    primary = qr.simulate([4, 5, 0, 1], 5, 2)
    independent = qr.timestamp_fifo([4, 5, 0, 1], 5, 2)
    expected = qr.Stats(served=8, dropped=2, waiting=6, residual=0)
    assert primary == expected
    assert independent == expected


def test_service_before_admission_changes_the_sample():
    wrong = _service_before_admission([4, 5, 0, 1], 5, 2)
    right = qr.simulate([4, 5, 0, 1], 5, 2)
    assert (right.served, right.dropped, right.waiting) == (8, 2, 6)
    assert wrong != (right.served, right.dropped, right.waiting)
    assert wrong == (6, 2, 14, 2)


def test_zero_capacity_drops_everything_without_waiting():
    batches = [4, 5, 0, 1]
    for service in (0, 1, 2, 8):
        primary = qr.simulate(batches, 0, service)
        independent = qr.timestamp_fifo(batches, 0, service)
        expected = qr.Stats(served=0, dropped=10, waiting=0, residual=0)
        assert primary == expected
        assert independent == expected


def test_zero_service_accumulates_waiting_and_matches_timestamp_fifo():
    batches = [4, 5, 0, 1]
    primary = qr.simulate(batches, 5, 0)
    independent = qr.timestamp_fifo(batches, 5, 0)
    assert primary == independent
    assert primary.served == 0
    assert primary.dropped == 5
    assert primary.waiting == 19
    assert primary.residual == 5


def test_thirty_six_cases_match_and_cover_zero_boundaries():
    cases = qr.iter_cases()
    assert len(cases) == 36
    assert [c[0] for c in cases] == list(range(1, 37))
    assert {c[1] for c in cases} == {0, 1, 2, 3, 5, 8}
    assert {c[2] for c in cases} == {0, 1, 2, 3, 5, 8}
    assert any(cap == 0 for _, cap, _ in cases)
    assert any(svc == 0 for _, _, svc in cases)

    pairs = {(cap, svc) for _, cap, svc in cases}
    assert len(pairs) == 36

    matches = 0
    for _, cap, svc in cases:
        primary = qr.simulate(qr.CASE_BATCHES, cap, svc)
        independent = qr.timestamp_fifo(qr.CASE_BATCHES, cap, svc)
        if primary == independent:
            matches += 1
    assert matches == 36


def test_zero_capacity_and_zero_service_coverage_in_matrix():
    zero_cap = [(i, svc) for i, cap, svc in qr.iter_cases() if cap == 0]
    zero_svc = [(i, cap) for i, cap, svc in qr.iter_cases() if svc == 0]
    assert len(zero_cap) == 6
    assert len(zero_svc) == 6
    assert 1 in {i for i, _ in zero_cap} & {i for i, _ in zero_svc}


def test_capacity_nine_fifo_timestamps_span_ticks_without_overwrite():
    batches = [5, 5]
    expected = qr.Stats(served=0, dropped=1, waiting=14, residual=9)
    assert qr.simulate(batches, 9, 0) == expected
    assert qr.timestamp_fifo(batches, 9, 0) == expected


@pytest.mark.parametrize("bad_capacity,bad_service", [(-1, 1), (1, -1), (-1, -1)])
def test_negative_capacity_or_service_rejected(bad_capacity, bad_service):
    with pytest.raises(ValueError):
        qr.simulate([1, 2], bad_capacity, bad_service)
    with pytest.raises(ValueError):
        qr.timestamp_fifo([1, 2], bad_capacity, bad_service)


def test_negative_arrivals_rejected_by_both_algorithms():
    with pytest.raises(ValueError):
        qr.simulate([1, -1], 2, 1)
    with pytest.raises(ValueError):
        qr.timestamp_fifo([1, -1], 2, 1)


def test_trace_generator_is_deterministic_and_matches_pinned_file():
    first = trace_gen.generate_bytes()
    second = trace_gen.generate_bytes(ticks=1_000_000)
    assert first == second
    assert len(first) == 1_000_000
    assert max(first) == 55
    assert min(first) == 0

    pinned_path = QDIR / "trace" / "trace_1m.bin"
    pinned = pinned_path.read_bytes()
    assert pinned == first
    digest = hashlib.sha256(pinned).hexdigest()
    assert digest == hashlib.sha256(first).hexdigest()
    sidecar = (QDIR / "trace" / "trace_1m.sha256").read_text(encoding="utf-8")
    assert digest in sidecar
    ok, message = trace_gen.check_trace(pinned_path, QDIR / "trace" / "trace_1m.sha256")
    assert ok, message


def test_run_trace_matches_simulate_and_is_repeatable():
    data = bytes([4, 5, 0, 1, 7, 2, 0, 3])
    result = qr.run_trace(data, capacity=5, service=2)
    aggregate = qr.simulate(data, 5, 2)
    assert (result.served, result.dropped, result.waiting, result.residual) == (
        aggregate.served,
        aggregate.dropped,
        aggregate.waiting,
        aggregate.residual,
    )
    expected_hash = 0
    for b in data:
        expected_hash = (expected_hash * 131 + b) % qr.HASH_MOD
    assert result.input_hash == expected_hash
    assert result == qr.run_trace(data, capacity=5, service=2)


def test_pinned_trace_totals_and_input_hash_are_stable():
    data = (QDIR / "trace" / "trace_1m.bin").read_bytes()
    first = qr.run_trace(data)
    second = qr.run_trace(data)
    assert first == second
    assert (first.bytes_read, first.input_hash) == (1_000_000, 642_610_787)
    assert (first.served, first.dropped, first.waiting, first.residual) == (
        1_998_725,
        13_697_885,
        2_897_891,
        3,
    )


def test_output_protocol_has_sample_36_cases_summary_and_skipped_trace():
    lines, ok = qr.build_output(b"")
    assert ok
    assert len(lines) == 39
    assert lines[0].startswith("sample cap=5 service=2 served=8 dropped=2 waiting=6 ")
    assert lines[0].endswith("parity=ok")
    assert len([ln for ln in lines if ln.startswith("case ")]) == 36
    assert lines[-2] == "summary cases=36 matched=36"
    assert lines[-1] == "trace bytes=0 skipped=1"
    assert all("parity=ok" in ln for ln in lines if ln.startswith("case "))


def test_invalid_trace_size_line_is_error_and_not_ok():
    lines, ok = qr.build_output(b"\x01\x02\x03")
    assert not ok
    assert lines[-1] == "trace bytes=3 error=input_size"


def test_committed_performance_samples_recompute_median_and_speedup():
    perf_path = QDIR / "results" / "performance.json"
    if not perf_path.is_file():
        pytest.skip("performance.json has not been generated")
    perf = json.loads(perf_path.read_text(encoding="utf-8"))
    py_raw = perf["python"]["samples_seconds"]
    nat_raw = perf["native"]["samples_seconds"]
    assert len(py_raw) == len(nat_raw) == perf["measured_runs_each"] == 15
    assert perf["warmup_runs_each"] == 3
    assert perf["claim_status"] == "unconfirmed"
    assert perf["correctness"]["outputs_identical"] is True
    assert perf["correctness"]["cases_matched"] == 36

    py_med = statistics.median(py_raw)
    nat_med = statistics.median(nat_raw)
    assert py_med == pytest.approx(perf["python"]["median_seconds"], abs=1e-9)
    assert nat_med == pytest.approx(perf["native"]["median_seconds"], abs=1e-9)
    speedup = py_med / nat_med
    assert speedup == pytest.approx(perf["speedup_python_over_native"], abs=1e-5)
    assert perf["native_faster_than_python"] is (speedup > 1.0)
    assert "meets_measured_wall_time_condition" not in perf
    assert "reconstructed Python reference" in perf["conclusion"]
    if speedup <= 1.0:
        assert "not faster" in perf["conclusion"]
        assert "no speedup is claimed" in perf["conclusion"]
    md_text = (QDIR / "results" / "performance.md").read_text(encoding="utf-8")
    assert "bounty condition" not in md_text.lower()
    assert "reconstructed Python reference" in md_text
    assert (
        "benchmarks/queue_replay/build/queue_replay_c < "
        "benchmarks/queue_replay/trace/trace_1m.bin"
    ) in md_text


def test_benchmark_reports_no_speedup_when_native_is_slower(monkeypatch):
    monkeypatch.setattr(compare, "timed_python", lambda _trace: 0.5)
    monkeypatch.setattr(compare, "timed_native", lambda _bin, _trace: 0.75)
    result = compare.benchmark(Path("/unused"), Path("/unused"), warmup=0, runs=2)
    assert result["speedup_python_over_native"] == pytest.approx(0.5 / 0.75, abs=1e-5)
    assert result["native_faster_than_python"] is False
    assert "meets_measured_wall_time_condition" not in result
    assert "reconstructed Python reference" in result["conclusion"]
    assert "not faster" in result["conclusion"]
    assert "no speedup is claimed" in result["conclusion"]


def test_benchmark_reports_measured_speedup_when_native_is_faster(monkeypatch):
    monkeypatch.setattr(compare, "timed_python", lambda _trace: 0.5)
    monkeypatch.setattr(compare, "timed_native", lambda _bin, _trace: 0.25)
    result = compare.benchmark(Path("/unused"), Path("/unused"), warmup=0, runs=2)
    assert result["speedup_python_over_native"] == pytest.approx(2.0)
    assert result["native_faster_than_python"] is True
    assert "meets_measured_wall_time_condition" not in result
    assert "reconstructed Python reference" in result["conclusion"]
    assert "2.00x" in result["conclusion"]
    assert "not faster" not in result["conclusion"]


def test_benchmark_alternates_order_and_keeps_all_samples(monkeypatch):
    calls = []

    def fake_py(_trace):
        calls.append("python")
        return 0.4

    def fake_native(_bin, _trace):
        calls.append("native")
        return 0.1

    monkeypatch.setattr(compare, "timed_python", fake_py)
    monkeypatch.setattr(compare, "timed_native", fake_native)
    result = compare.benchmark(Path("/unused"), Path("/unused"), warmup=1, runs=3)
    # 1 warmup pair + 3 alternating measured rounds => 4 calls per backend
    assert calls.count("python") == calls.count("native") == 4
    assert result["run_order"] == ["python,native", "native,python", "python,native"]
    assert len(result["python"]["samples_seconds"]) == 3
    assert len(result["native"]["samples_seconds"]) == 3


@pytest.mark.skipif(shutil.which("gcc") is None, reason="gcc not available")
def test_native_build_and_cross_language_parity():
    env = compare.command_env()
    trace_path = QDIR / "trace" / "trace_1m.bin"
    ok, message = trace_gen.check_trace(trace_path, QDIR / "trace" / "trace_1m.sha256")
    assert ok, message
    data = trace_path.read_bytes()
    build = compare.build_native(env)
    parsed, output = compare.correctness_gate(
        build["binary"], trace_path, data, hashlib.sha256(data).hexdigest()
    )
    assert parsed["outputs_identical"] is True
    assert parsed["summary"] == {"cases": 36, "matched": 36}
    assert parsed["sample"]["served"] == 8
    assert parsed["sample"]["dropped"] == 2
    assert parsed["sample"]["waiting"] == 6
    assert parsed["trace"]["bytes"] == 1_000_000
    assert parsed["trace"]["input_hash"] == 642_610_787
    assert parsed["empty_input_match"] is True
    assert parsed["invalid_size_input_match"] is True
    assert output.decode("utf-8").splitlines()[-1].startswith("trace bytes=1000000 ")

    # Built C must be a real native program with the queue loops generated from .ltl.
    ltl = (QDIR / "lateralus" / "queue_replay.ltl").read_text(encoding="utf-8")
    c_src = build["c_source"].read_text(encoding="utf-8")
    assert "fn simulate(" in ltl and "fn fifo_check(" in ltl
    assert "extern fn getchar() -> i32" in ltl
    assert "if cap > 64" in ltl
    assert "fifo_check(9, 0, 5, 5, 0, 0, 0, 0, 0, 0, 2)" in ltl
    assert "import" not in ltl.lower()
    assert "extern int32_t getchar(void);" in c_src
    assert "static Stats simulate(" in c_src
    assert "static Stats fifo_check(" in c_src
    assert "ltl_main();" in c_src
    assert "PyObject" not in c_src and "python" not in c_src.lower()
