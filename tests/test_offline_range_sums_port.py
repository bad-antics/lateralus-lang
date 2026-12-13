"""Parity and compilation tests for examples/ports/offline_range_sums."""
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PY_REF = ROOT / "examples" / "ports" / "offline_range_sums" / "offline_range_sums.py"
LTL_SRC = ROOT / "examples" / "ports" / "offline_range_sums" / "offline_range_sums.ltl"


def _load_py_ref():
    spec = importlib.util.spec_from_file_location("offline_range_sums_ref", PY_REF)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_issue_worked_example():
    mod = _load_py_ref()
    prefix = mod.build_prefix_sums([-3, 7, 0, 5, -2])
    assert mod.range_sum(prefix, 0, 5) == 7
    assert mod.range_sum(prefix, 1, 4) == 12
    assert mod.range_sum(prefix, 2, 2) == 0
    assert mod.range_sum(prefix, 4, 5) == -2


def test_empty_array():
    mod = _load_py_ref()
    prefix = mod.build_prefix_sums([])
    assert prefix == [0]
    assert mod.range_sum(prefix, 0, 0) == 0


def test_repeated_queries_are_idempotent():
    mod = _load_py_ref()
    prefix = mod.build_prefix_sums([-3, 7, 0, 5, -2])
    assert mod.range_sum(prefix, 0, 5) == mod.range_sum(prefix, 0, 5) == 7


def test_invalid_bounds_rejected():
    mod = _load_py_ref()
    n = 5
    assert mod.is_valid_range(n, -1, 2) is False  # l < 0
    assert mod.is_valid_range(n, 3, 2) is False  # l > r
    assert mod.is_valid_range(n, 0, 6) is False  # r > n
    assert mod.is_valid_range(n, 0, 5) is True
    assert mod.is_valid_range(n, 2, 2) is True  # empty half-open range is valid


def test_run_workload_is_deterministic():
    mod = _load_py_ref()
    checksum, errors = mod.run_workload(50_000, 50_000)
    assert (checksum, errors) == (-65064, 7143)
    # Re-running with the same inputs must reproduce the same result.
    assert mod.run_workload(50_000, 50_000) == (checksum, errors)


def test_lateralus_check_passes():
    proc = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "check", str(LTL_SRC)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout


def test_lateralus_interpreter_matches_python():
    proc = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(LTL_SRC)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()

    mod = _load_py_ref()
    prefix = mod.build_prefix_sums([-3, 7, 0, 5, -2])
    empty_prefix = mod.build_prefix_sums([])
    checksum, errors = mod.run_workload(50_000, 50_000)
    expected = [
        f"range[0,5)={mod.range_sum(prefix, 0, 5)}",
        f"range[1,4)={mod.range_sum(prefix, 1, 4)}",
        f"range[2,2)={mod.range_sum(prefix, 2, 2)}",
        f"range[4,5)={mod.range_sum(prefix, 4, 5)}",
        f"empty[0,0)={mod.range_sum(empty_prefix, 0, 0)}",
        f"repeated={mod.range_sum(prefix, 0, 5)},{mod.range_sum(prefix, 0, 5)}",
        f"invalid(-1,2)={mod.is_valid_range(5, -1, 2)}",
        f"invalid(3,2)={mod.is_valid_range(5, 3, 2)}",
        f"invalid(0,6)={mod.is_valid_range(5, 0, 6)}",
        f"n=50000 q=50000 checksum={checksum} errors={errors}",
    ]
    assert lines == expected


@pytest.mark.skipif(shutil.which("gcc") is None, reason="gcc required for C99 build")
def test_lateralus_c_port_matches_python(tmp_path):
    c_out = tmp_path / "offline_range_sums.c"
    exe_out = tmp_path / "offline_range_sums"
    trans = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "c", str(LTL_SRC), "-o", str(c_out)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert trans.returncode == 0, trans.stderr or trans.stdout

    comp = subprocess.run(
        ["gcc", "-O3", str(c_out), "-lm", "-o", str(exe_out)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert comp.returncode == 0, comp.stderr

    exe_res = subprocess.run([str(exe_out)], capture_output=True, text=True, check=True)
    lines = exe_res.stdout.strip().splitlines()

    mod = _load_py_ref()
    checksum, errors = mod.run_workload(50_000, 50_000)
    # The native-C bool-to-string is lowercase ("false"/"true") vs. the
    # Python/interpreter "False"/"True" -- a backend formatting quirk, not
    # a logic difference (see README.md) -- so compare case-insensitively.
    prefix = mod.build_prefix_sums([-3, 7, 0, 5, -2])
    empty_prefix = mod.build_prefix_sums([])
    expected = [
        f"range[0,5)={mod.range_sum(prefix, 0, 5)}",
        f"range[1,4)={mod.range_sum(prefix, 1, 4)}",
        f"range[2,2)={mod.range_sum(prefix, 2, 2)}",
        f"range[4,5)={mod.range_sum(prefix, 4, 5)}",
        f"empty[0,0)={mod.range_sum(empty_prefix, 0, 0)}",
        f"repeated={mod.range_sum(prefix, 0, 5)},{mod.range_sum(prefix, 0, 5)}",
        f"invalid(-1,2)={mod.is_valid_range(5, -1, 2)}",
        f"invalid(3,2)={mod.is_valid_range(5, 3, 2)}",
        f"invalid(0,6)={mod.is_valid_range(5, 0, 6)}",
        f"n=50000 q=50000 checksum={checksum} errors={errors}",
    ]
    assert [l.lower() for l in lines] == [l.lower() for l in expected]
