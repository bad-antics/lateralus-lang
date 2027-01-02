"""
tests/test_benchmarks_harness.py — correctness cross-check must report
INCOMPLETE when a requested backend fails (#2288)
"""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "benchmarks"))


def test_failed_backend_reports_incomplete(capsys):
    import run_benchmarks as bench
    with tempfile.TemporaryDirectory() as tmp:
        bench.RESULTS = Path(tmp)
        old_argv = sys.argv
        sys.argv = ["bench", "--filter", "fib", "--backends", "python,lateralus",
                    "--iters", "1", "--warmup", "0",
                    "--json", str(Path(tmp) / "r.json")]
        try:
            with patch.object(bench, "have", return_value=False), \
                 patch.object(bench, "time_cmd",
                              side_effect=[(0.1, "55"), RuntimeError("interpreter failed")]):
                rc = bench.main()
        finally:
            sys.argv = old_argv
        out = capsys.readouterr().out
        assert rc == 1
        assert "INCOMPLETE" in out
        # timing for the successful backend is preserved in the report
        assert "'python': '55'" in out
