"""Regression tests for the `lateralus test` command."""

from pathlib import Path
import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    ("expected", "returncode", "summary"),
    [
        (2, 0, "1 passed  0 failed"),
        (3, 1, "0 passed  1 failed"),
    ],
)
def test_cli_test_runs_registered_functions(tmp_path, expected, returncode, summary):
    source = tmp_path / "arithmetic.ltl"
    source.write_text(
        f'@test\nfn addition() {{ assert_eq(1 + 1, {expected}, "addition") }}\n',
        encoding="utf-8",
    )
    repo = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "test", str(source)],
        cwd=repo,
        env={**os.environ, "PYTHONPATH": str(repo), "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        encoding="utf-8",
        timeout=30,
    )

    assert result.returncode == returncode, result.stderr
    assert "addition" in result.stdout
    assert summary in result.stdout
