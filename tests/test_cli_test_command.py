"""Regression tests for the `lateralus test` command."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_cli_test_runs_compiled_python_and_reports_pass(tmp_path: Path) -> None:
    source = tmp_path / "sample.ltl"
    source.write_text(
        "@test\n"
        "fn test_truth() {\n"
        "    let value = 1\n"
        "}\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "test", str(source)],
        cwd=ROOT,
        env={"PYTHONPATH": str(ROOT)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "1 passed" in result.stdout
    assert "0 failed" in result.stdout
