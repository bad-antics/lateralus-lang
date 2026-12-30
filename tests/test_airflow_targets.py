"""Tests for examples/airflow_targets.ltl (bounty #3408).

Compiles the example to C, builds it with the system C compiler, and checks
that native output matches both the Python reference and the interpreter.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "airflow_targets.ltl"
REFERENCE = ROOT / "examples" / "airflow_targets.py"
HAS_CC = shutil.which("gcc") or shutil.which("cc")


def _run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)


def test_python_reference_vectors():
    proc = _run([sys.executable, str(REFERENCE)], cwd=ROOT)
    assert proc.returncode == 0, proc.stderr
    lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    assert lines[:10] == ["low", "1", "high", "1", "shortfall", "41", "excess", "41", "balanced", "0"]
    assert lines[-4:] == ["30146", "29882", "2123494", "2109365"]


def test_lateralus_interpreted_vectors():
    proc = _run([sys.executable, "-m", "lateralus_lang", "run", str(EXAMPLE)], cwd=ROOT)
    assert proc.returncode == 0, proc.stderr
    out = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    assert out[:10] == ["low", "1", "high", "1", "shortfall", "41", "excess", "41", "balanced", "0"]
    assert out[-4:] == ["30146", "29882", "2123494", "2109365"]


@pytest.mark.skipif(not HAS_CC, reason="no C compiler available")
def test_native_c_matches_reference(tmp_path):
    cc = shutil.which("gcc") or shutil.which("cc")
    c_path = tmp_path / "airflow_targets.c"
    bin_path = tmp_path / "airflow_targets"

    proc = _run([sys.executable, "-m", "lateralus_lang", "c", str(EXAMPLE), "-o", str(c_path)], cwd=ROOT)
    assert proc.returncode == 0, proc.stderr
    assert c_path.exists()

    proc = _run([cc, "-std=c99", "-O2", str(c_path), "-o", str(bin_path)], cwd=ROOT)
    assert proc.returncode == 0, proc.stderr

    proc = _run([str(bin_path)], cwd=ROOT)
    assert proc.returncode == 0, proc.stderr
    out = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    assert out[:10] == ["low", "1", "high", "1", "shortfall", "41", "excess", "41", "balanced", "0"]
    assert out[-4:] == ["30146", "29882", "2123494", "2109365"]

    ref = _run([sys.executable, str(REFERENCE)], cwd=ROOT)
    assert ref.returncode == 0
    assert out == [ln.strip() for ln in ref.stdout.splitlines() if ln.strip()]


@pytest.mark.skipif(not HAS_CC, reason="no C compiler available")
def test_benchmark_speed_report(tmp_path):
    """Report median wall time for Python and native over one workload."""
    import statistics
    import time

    cc = shutil.which("gcc") or shutil.which("cc")
    c_path = tmp_path / "airflow_targets.c"
    bin_path = tmp_path / "airflow_targets"
    assert _run([sys.executable, "-m", "lateralus_lang", "c", str(EXAMPLE), "-o", str(c_path)], cwd=ROOT).returncode == 0
    assert _run([cc, "-std=c99", "-O2", str(c_path), "-o", str(bin_path)], cwd=ROOT).returncode == 0

    native = []
    for _ in range(5):
        start = time.perf_counter()
        assert _run([str(bin_path)], cwd=ROOT).returncode == 0
        native.append(time.perf_counter() - start)

    python_times = []
    for _ in range(3):
        start = time.perf_counter()
        assert _run([sys.executable, str(REFERENCE)], cwd=ROOT).returncode == 0
        python_times.append(time.perf_counter() - start)

    assert statistics.median(native) > 0
    assert statistics.median(python_times) > 0
    print(f"native_median={statistics.median(native):.6f}s python_median={statistics.median(python_times):.6f}s")
