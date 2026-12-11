"""CLI regression tests for `lateralus test`.

The test subcommand used to crash on current main: CompileResult exposes
generated Python as `python_src`, not `code`. These tests also lock in a
non-zero exit status when an `@test` fails, UTF-8 temp files, and a
PYTHONPATH that lets the generated program import `lateralus_lang`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _run_test(src: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "test", str(src)],
        cwd=REPO,
        capture_output=True,
        text=True,
    )


@pytest.mark.e2e
def test_cli_test_passes_and_exits_zero(tmp_path: Path) -> None:
    src = tmp_path / "ok.ltl"
    src.write_text(
        """
fn add(a: int, b: int) -> int {
    return a + b
}

@test
fn test_add() {
    assert_eq(add(2, 40), 42)
}
"""
    )
    result = _run_test(src)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "1 passed" in result.stdout
    assert "0 failed" in result.stdout
    assert "AttributeError" not in result.stderr
    assert "AttributeError" not in result.stdout


@pytest.mark.e2e
def test_cli_test_fails_and_exits_nonzero(tmp_path: Path) -> None:
    src = tmp_path / "bad.ltl"
    src.write_text(
        """
@test
fn test_boom() {
    assert_eq(1, 2)
}
"""
    )
    result = _run_test(src)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "0 passed" in result.stdout
    assert "1 failed" in result.stdout
    assert "assert_eq failed" in result.stdout


@pytest.mark.e2e
def test_cli_test_runs_an_aoc_day() -> None:
    src = REPO / "examples" / "advent_of_code" / "2024" / "day01.ltl"
    result = _run_test(src)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "failed" in result.stdout
    assert "0 failed" in result.stdout
