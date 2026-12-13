"""Regression tests for benchmarks/run_benchmarks.py (issue #1884).

The harness used to keep only the final measured output per backend, so an
incorrect early iteration was invisible whenever the last output matched the
reference. These tests mock time_cmd (no Lateralus runtime, compiler, or
Node.js required) and exercise the same comparison helpers main() uses.
"""
import importlib.util
import json
import re
import statistics
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

HARNESS_PATH = (
    Path(__file__).resolve().parent.parent / "benchmarks" / "run_benchmarks.py"
)


def _load_harness():
    spec = importlib.util.spec_from_file_location(
        "run_benchmarks_under_test", HARNESS_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


h = _load_harness()


def _fake_measure(outputs, times=None):
    """Build a measure()-shaped result without starting any process."""
    times = times or [0.1] * len(outputs)
    return {
        "min": min(times),
        "median": statistics.median(times),
        "mean": statistics.mean(times),
        "samples": list(times),
        "output": outputs[-1],
        "outputs": list(outputs),
        "output_stable": all(o == outputs[0] for o in outputs),
    }


def _measure_with(outputs, times=None):
    times = times or [0.1] * len(outputs)
    with patch.object(h, "time_cmd", side_effect=zip(times, outputs)):
        return h.measure(["mock"], warmup=0, iters=len(outputs))


# ── measure(): every output retained, flag covers all iterations ─────────


@pytest.mark.parametrize(
    ("pair", "expected_outputs", "expected_output", "expected_stable"),
    [
        (("42", "42"), ["42", "42"], "42", True),
        (("41", "42"), ["41", "42"], "42", False),
        (("42", "41"), ["42", "41"], "41", False),
    ],
)
def test_measure_records_all_outputs(pair, expected_outputs, expected_output, expected_stable):
    r = _measure_with(list(pair))
    assert r["outputs"] == expected_outputs
    # "output" keeps its historical meaning: the last measured output.
    assert r["output"] == expected_output
    assert r["output_stable"] is expected_stable


def test_measure_excludes_warmup_from_outputs():
    with patch.object(
        h, "time_cmd", side_effect=[(0.9, "warm"), (0.1, "42"), (0.2, "42")]
    ):
        r = h.measure(["mock"], warmup=1, iters=2)
    assert r["outputs"] == ["42", "42"]
    assert r["samples"] == [0.1, 0.2]
    assert r["output_stable"] is True


def test_measure_detects_middle_iteration_mismatch():
    # Only the middle iteration is wrong: comparing just first vs last would miss it.
    r = _measure_with(["42", "41", "42"])
    assert r["outputs"] == ["42", "41", "42"]
    assert r["output"] == "42"
    assert r["output_stable"] is False


# ── Issue's three pairs, mirroring the reproducer against the fixed check ──


@pytest.mark.parametrize(
    ("pair", "expect_ok"),
    [
        (("42", "42"), True),
        (("41", "42"), False),
        (("42", "41"), False),
    ],
)
def test_regression_three_pairs(pair, expect_ok):
    r = _measure_with(list(pair))
    backs = {"candidate": r, "reference": {"output": "42"}}
    ok, outs, unstable = h.cross_check_outputs(backs)
    assert outs == {"candidate": pair[-1], "reference": "42"}
    assert ok is expect_ok
    assert unstable == ([] if expect_ok else ["candidate"])


# ── main() wiring: the verdict the harness itself prints and persists ───


@pytest.mark.parametrize(
    ("candidate_outputs", "expected_status"),
    [
        (["42", "42"], "OK"),
        (["41", "42"], "MISMATCH"),
        (["42", "41"], "MISMATCH"),
    ],
)
def test_main_prints_verdict(candidate_outputs, expected_status, tmp_path, monkeypatch, capsys):
    # Drive main() end-to-end with mocked measurement so that reverting its
    # correctness section to the old last-output comparison fails this test.
    monkeypatch.setattr(h, "RESULTS", tmp_path)
    monkeypatch.setattr(h, "have", lambda tool: False)
    results = [_fake_measure(candidate_outputs), _fake_measure(["42", "42"])]
    argv = [
        "run_benchmarks.py",
        "--filter", "fib",
        "--backends", "lateralus,python",
        "--iters", "2",
        "--warmup", "0",
        "--json", str(tmp_path / "results.json"),
    ]
    with patch.object(h, "measure", side_effect=results), patch.object(sys, "argv", argv):
        rc = h.main()
    assert rc == 0
    out = capsys.readouterr().out
    verdict_lines = [
        ln for ln in out.splitlines() if "fib" in ln and "{" in ln and "min=" not in ln
    ]
    assert len(verdict_lines) == 1
    match = re.search(r"\b(?:OK|MISMATCH)\b", verdict_lines[0])
    assert match is not None
    assert match.group(0) == expected_status
    data = json.loads((tmp_path / "results.json").read_text())
    assert data["benchmarks"]["fib"]["lateralus"]["output_stable"] is (expected_status == "OK")


# ── Unstable backends fail the bench; they are not silently dropped ─────


def test_unstable_backend_not_saved_by_dropping():
    stable_a = _measure_with(["42", "42"])
    stable_b = _measure_with(["42", "42"])
    unstable = _measure_with(["41", "42"])  # last output matches everyone else
    backs = {"lateralus": stable_a, "python": stable_b, "node": unstable}
    # Dropping "node" would leave a single unique value ("42") and fake OK.
    ok, outs, unstable_names = h.cross_check_outputs(backs)
    assert ok is False
    assert unstable_names == ["node"]
    assert set(outs.values()) == {"42"}


def test_reference_unstable_also_fails():
    candidate = _measure_with(["42", "42"])
    reference = {"output": "42", "outputs": ["41", "42"], "output_stable": False}
    ok, _outs, unstable = h.cross_check_outputs(
        {"candidate": candidate, "reference": reference}
    )
    assert ok is False
    assert unstable == ["reference"]


# ── Backwards compatibility of hand-built / older result dicts ──────────


def test_plain_output_dict_compat():
    # No output_stable key: treated as stable (e.g. sibling backends built by hand).
    ok, outs, unstable = h.cross_check_outputs({"a": {"output": "42"}, "b": {"output": "42"}})
    assert ok is True
    assert unstable == []
    assert outs == {"a": "42", "b": "42"}
    # Entries without any output (failed builds) are still ignored.
    ok, outs, _ = h.cross_check_outputs({"a": {"output": "42"}, "c99": {"error": "gcc failed"}})
    assert ok is True
    assert outs == {"a": "42"}
    # No comparable backend at all: never OK, matching the old behaviour.
    ok, outs, _ = h.cross_check_outputs({"c99": {"error": "gcc failed"}})
    assert ok is False
    assert outs == {}


# ── Timings are preserved verbatim and still drive min/median/mean ─────


def test_timings_fully_retained():
    r = _measure_with(["42", "41", "42"], times=[0.1, 0.3, 0.2])
    assert r["samples"] == [0.1, 0.3, 0.2]
    assert r["min"] == pytest.approx(0.1)
    assert r["median"] == pytest.approx(0.2)
    assert r["mean"] == pytest.approx(0.2)
    # Correctness metadata flags the inconsistency without touching the timings.
    assert r["output_stable"] is False
    assert len(r["samples"]) == len(r["outputs"]) == 3
