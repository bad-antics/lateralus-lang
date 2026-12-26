"""Regression tests for --backends parsing in benchmarks/run_benchmarks.py (#2917)."""
import contextlib
import io
import sys
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[1] / "benchmarks"


def _load_runner(monkeypatch):
    if str(BENCH_DIR) not in sys.path:
        sys.path.insert(0, str(BENCH_DIR))
    sys.modules.pop("run_benchmarks", None)
    import run_benchmarks as b
    return b


def _run(monkeypatch, tmp_path, arg, available=()):
    b = _load_runner(monkeypatch)
    b.have = lambda tool: tool in available
    b.measure = lambda *a, **kw: dict(output="42", min=1, median=1)
    b.RESULTS = tmp_path
    monkeypatch.setattr(sys, "argv", ["run", "--filter", "fib", "--backends", arg])
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            rc = b.main()
    except SystemExit as e:
        rc = e.code
    return rc, out.getvalue()


def test_whitespace_is_trimmed(monkeypatch, tmp_path):
    rc, out = _run(monkeypatch, tmp_path, "python, lateralus")
    assert rc == 0
    assert "python" in out and "lateralus" in out
    assert "MISMATCH" not in out


@pytest.mark.parametrize("arg", ["python,typo", "python,", ","])
def test_unknown_or_empty_backend_is_rejected(monkeypatch, tmp_path, arg):
    rc, out = _run(monkeypatch, tmp_path, arg)
    assert rc == 2
    assert "=== fib ===" not in out


def test_duplicate_backend_runs_once(monkeypatch, tmp_path):
    rc, out = _run(monkeypatch, tmp_path, "python,python,python")
    assert rc == 0
    assert out.count("min=1.0000s") == 1
    assert "MISMATCH" not in out


def test_duplicate_unavailable_backend_is_removed(monkeypatch, tmp_path):
    rc, out = _run(monkeypatch, tmp_path, "python,node,node", available=("python",))
    assert rc == 0
    assert "skipping node" in out
    assert "=== fib ===" in out


def test_all_requested_backends_unavailable_is_rejected(monkeypatch, tmp_path):
    rc, out = _run(monkeypatch, tmp_path, "node", available=())
    assert rc == 2
    assert "=== fib ===" not in out
