"""Regression tests for the Python -> Lateralus Korselt Carmichael scanner port."""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLE = REPO_ROOT / "examples" / "carmichael_korselt_port.ltl"
REFERENCE = REPO_ROOT / "examples" / "carmichael_korselt_reference.py"
EXPECTED = "limit: 1000000\ncount: 43\nsum: 12694725\n"


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(cmd, cwd=REPO_ROOT, env=env, capture_output=True, text=True, timeout=120)


def test_python_reference_matches_oeis_a002997() -> None:
    proc = _run([sys.executable, str(REFERENCE)])
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.replace("\r\n", "\n") == EXPECTED


def test_lateralus_python_backend_matches_reference() -> None:
    proc = _run([sys.executable, "-m", "lateralus_lang", "run", str(EXAMPLE)])
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.replace("\r\n", "\n") == EXPECTED


@pytest.mark.skipif(shutil.which("gcc") is None, reason="gcc is not installed")
def test_native_c_port_matches_reference(tmp_path: pathlib.Path) -> None:
    c_file = tmp_path / "carmichael.c"
    bin_file = tmp_path / "carmichael"
    transpile = _run([sys.executable, "-m", "lateralus_lang", "c", str(EXAMPLE), "-o", str(c_file)])
    assert transpile.returncode == 0, transpile.stderr

    compile_proc = subprocess.run(
        ["gcc", "-std=c99", "-O2", str(c_file), "-lm", "-o", str(bin_file)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert compile_proc.returncode == 0, compile_proc.stderr

    exec_proc = subprocess.run([str(bin_file)], capture_output=True, text=True, timeout=60)
    assert exec_proc.returncode == 0, exec_proc.stderr
    assert exec_proc.stdout.replace("\r\n", "\n") == EXPECTED
