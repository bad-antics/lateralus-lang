"""
tests/test_benchmark_args.py — regression for issue #3145.

`--iters 0` (or negative warmup) used to run the backends, overwrite the
existing benchmark reports with a failed run and still exit 0. Invalid
counts must be rejected before any backend runs, with exit code 2, and the
previous report files must stay byte-identical.
"""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SCRIPT = ROOT / "benchmarks" / "run_benchmarks.py"


@pytest.mark.parametrize(
    "iters,warmup",
    [(0, 0), (-1, 0), (1, -1)],
)
def test_invalid_counts_rejected_and_reports_preserved(tmp_path, iters, warmup):
    json_report = tmp_path / "results.json"
    md_report = tmp_path / "results.md"
    json_report.write_text('{"previous": true}\n', encoding="utf-8")
    md_report.write_text("# previous report\n", encoding="utf-8")
    before = (json_report.read_bytes(), md_report.read_bytes())

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--filter",
            "sieve",
            "--backends",
            "python",
            "--iters",
            str(iters),
            "--warmup",
            str(warmup),
            "--json",
            str(json_report),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 2, proc.stderr
    assert (
        "--iters must be at least 1" in proc.stderr
        or "--warmup must be non-negative" in proc.stderr
    )
    assert (json_report.read_bytes(), md_report.read_bytes()) == before
