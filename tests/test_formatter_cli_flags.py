"""Regression tests for ltlfmt when --check and --diff are combined (#2921)."""
import subprocess
import sys
from pathlib import Path

FORMATTER = Path(__file__).resolve().parents[1] / "lateralus_lang" / "formatter.py"
DIRTY = b"let x = 1  \n"
CLEAN = b"let x = 1\n"


def run_fmt(tmp_path, content, *flags):
    f = tmp_path / "one.ltl"
    f.write_bytes(content)
    p = subprocess.run([sys.executable, str(FORMATTER), *flags, str(f)],
                       capture_output=True, text=True)
    return p, f.read_bytes()


def test_check_and_diff_prints_hunk_and_exits_1(tmp_path):
    for flags in (("--check", "--diff"), ("--diff", "--check")):
        p, data = run_fmt(tmp_path, DIRTY, *flags)
        assert p.returncode == 1
        assert "-let x = 1  " in p.stdout
        assert "+let x = 1" in p.stdout
        assert data == DIRTY
        assert "Would reformat" not in p.stdout


def test_check_and_diff_clean_file_exits_0(tmp_path):
    p, data = run_fmt(tmp_path, CLEAN, "--check", "--diff")
    assert p.returncode == 0
    assert data == CLEAN


def test_check_only_unchanged(tmp_path):
    p, data = run_fmt(tmp_path, DIRTY, "--check")
    assert p.returncode == 1
    assert "Would reformat" in p.stdout
    assert data == DIRTY


def test_diff_only_prints_hunk_and_exits_0(tmp_path):
    p, data = run_fmt(tmp_path, DIRTY, "--diff")
    assert p.returncode == 0
    assert "-let x = 1  " in p.stdout
    assert data == DIRTY
