"""Regression tests for the Python -> Lateralus squarefree port.

The port keeps the same trial-division algorithm as its Python reference.
These tests pin the reference output, run the Lateralus Python backend, and
(where a C toolchain is available) compile the generated C99 and compare it
with the reference byte for byte.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLE = REPO_ROOT / "examples" / "squarefree_port.ltl"
REFERENCE = REPO_ROOT / "examples" / "squarefree_reference.py"
EXPECTED = "limit: 500000\nsquarefree: 303958\n"


def run(cmd: list[str], *, cwd: pathlib.Path = REPO_ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)


def test_python_reference_matches_pinned_output() -> None:
    proc = run([sys.executable, str(REFERENCE)])
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == EXPECTED


def test_lateralus_python_backend_matches_reference() -> None:
    proc = run([sys.executable, str(REPO_ROOT / "bin" / "ltlc"), "run", str(EXAMPLE)])
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == EXPECTED


@pytest.mark.skipif(shutil.which("gcc") is None, reason="gcc is not installed")
def test_native_c_port_matches_reference(tmp_path: pathlib.Path) -> None:
    c_file = tmp_path / "squarefree.c"
    binary = tmp_path / "squarefree"
    transpiled = run(
        [sys.executable, str(REPO_ROOT / "bin" / "ltlc"), "c", str(EXAMPLE), "-o", str(c_file)]
    )
    assert transpiled.returncode == 0, transpiled.stderr
    compiled = run(["gcc", "-std=c99", "-O2", str(c_file), "-o", str(binary)])
    assert compiled.returncode == 0, compiled.stderr
    proc = run([str(binary)])
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == EXPECTED
