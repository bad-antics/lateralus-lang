"""
Tests for the Mandelbrot escape-time checksum port (issue #2575).

Three layers:
1. Known single-point escape counts for the Python reference.
2. An independent small-grid recomputation that must agree with the
   reference module's escape_count.
3. The Lateralus port transpiled with `lateralus c`, compiled with
   cc -O2, and run on the full 400x400 grid: its output must equal
   the pinned checksum (28258218 total iterations, 27505 interior
   points), which the Python reference also produces.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PORT_DIR = REPO_ROOT / "examples" / "ports" / "mandelbrot"
sys.path.insert(0, str(PORT_DIR))

from mandelbrot import escape_count  # noqa: E402

EXPECTED_TOTAL = 28258218
EXPECTED_INTERIOR = 27505


def test_escape_count_known_points():
    # Interior points never escape.
    assert escape_count(0.0, 0.0) == 1000
    assert escape_count(-2.0, 0.0) == 1000  # orbit reaches fixed point 2
    assert escape_count(0.0, 1.0) == 1000  # orbit cycles -1+i <-> -i
    # Exterior points with hand-traced orbits.
    assert escape_count(2.0, 0.0) == 2  # 0 -> 2 -> 6 (escapes)
    assert escape_count(1.0, 0.0) == 3  # 0 -> 1 -> 2 -> 5 (escapes)
    assert escape_count(0.0, 2.0) == 2  # 0 -> 2i -> -4+2i (escapes)


def _independent_escape(cx, cy, max_iter):
    z = 0j
    c = complex(cx, cy)
    for count in range(max_iter):
        if z.real * z.real + z.imag * z.imag > 4.0:
            return count
        z = z * z + c
    return max_iter


def test_small_grid_matches_independent_recomputation():
    width = height = 40
    max_iter = 200
    total_ref = 0
    total_ind = 0
    for py in range(height):
        cy = -1.25 + 2.5 * py / (height - 1)
        for px in range(width):
            cx = -2.5 + 3.5 * px / (width - 1)
            total_ref += _escape_capped(cx, cy, max_iter)
            total_ind += _independent_escape(cx, cy, max_iter)
    assert total_ref == total_ind


def _escape_capped(cx, cy, max_iter):
    zr = 0.0
    zi = 0.0
    count = 0
    while count < max_iter:
        zr2 = zr * zr
        zi2 = zi * zi
        if zr2 + zi2 > 4.0:
            break
        zi = 2.0 * zr * zi + cy
        zr = zr2 - zi2 + cx
        count += 1
    return count


@pytest.mark.skipif(shutil.which("cc") is None, reason="cc not available")
def test_lateralus_port_prints_pinned_checksum(tmp_path):
    c_file = tmp_path / "mandelbrot.c"
    binary = tmp_path / "mandelbrot"
    transpile = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "c",
         str(PORT_DIR / "mandelbrot.ltl"), "-o", str(c_file)],
        capture_output=True, text=True, cwd=REPO_ROOT, timeout=120,
    )
    assert transpile.returncode == 0, transpile.stderr
    compile_run = subprocess.run(
        ["cc", "-O2", "-o", str(binary), str(c_file)],
        capture_output=True, text=True, timeout=120,
    )
    assert compile_run.returncode == 0, compile_run.stderr
    run = subprocess.run(
        [str(binary)], capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stderr
    total, interior = run.stdout.split()
    assert int(total) == EXPECTED_TOTAL
    assert int(interior) == EXPECTED_INTERIOR
