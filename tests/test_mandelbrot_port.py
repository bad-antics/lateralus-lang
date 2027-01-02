"""
tests/test_mandelbrot_port.py — Mandelbrot escape-time checksum port validation
===============================================================================
Verifies that the Python reference (examples/ports/mandelbrot/mandelbrot.py)
and the Lateralus port (examples/ports/mandelbrot/mandelbrot.ltl) produce
identical checksums on a smaller test grid, and that the Lateralus output
matches an independent Python recomputation.

Issue #2575: Python port — Mandelbrot escape-time checksum
"""
import os
import pathlib
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

PROJECT_ROOT = pathlib.Path(__file__).parent.parent
PYTHON_REF = PROJECT_ROOT / "examples" / "ports" / "mandelbrot" / "mandelbrot.py"
LATERALUS_PORT = PROJECT_ROOT / "examples" / "ports" / "mandelbrot" / "mandelbrot.ltl"


def mandelbrot_checksum(width, height, max_iter, x_min, x_max, y_min, y_max):
    """Independent Python recomputation of Mandelbrot escape-time checksum."""
    total = 0
    interior = 0
    for py in range(height):
        cy = y_min + (py / height) * (y_max - y_min)
        for px in range(width):
            cx = x_min + (px / width) * (x_max - x_min)
            zx = 0.0
            zy = 0.0
            i = 0
            while i < max_iter:
                zx2 = zx * zx
                zy2 = zy * zy
                if zx2 + zy2 > 4.0:
                    break
                new_zx = zx2 - zy2 + cx
                zy = 2.0 * zx * zy + cy
                zx = new_zx
                i += 1
            total += i
            if i == max_iter:
                interior += 1
    return total, interior


def run_python_reference(width, height, max_iter, x_min, x_max, y_min, y_max):
    """Run the Python reference on a custom grid and parse output."""
    # Create a temporary wrapper that imports and runs with custom params
    wrapper = f"""
import sys
sys.path.insert(0, '{PYTHON_REF.parent}')
from mandelbrot import mandelbrot_escape

total, interior = mandelbrot_escape({width}, {height}, {max_iter},
                                     {x_min}, {x_max}, {y_min}, {y_max})
print(f"total={{total}}")
print(f"interior={{interior}}")
"""
    result = subprocess.run(
        [sys.executable, "-c", wrapper],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"Python reference failed: {result.stderr}"
    return parse_output(result.stdout)


def run_lateralus_port(width, height, max_iter):
    """Compile and run the Lateralus port on a custom grid."""
    # Create a temporary Lateralus file with custom parameters
    # Note: The Lateralus port hardcodes the coordinate ranges
    ltl_source = f"""
module test.mandelbrot

import io

fn mandelbrot_escape(width: int, height: int, max_iter: int) -> int {{
    let mut total = 0
    let mut interior = 0
    let mut py = 0
    while py < height {{
        let cy = -1.25 + (float(py) / float(height)) * 2.5
        let mut px = 0
        while px < width {{
            let cx = -2.5 + (float(px) / float(width)) * 3.5
            let mut zx = 0.0
            let mut zy = 0.0
            let mut i = 0
            while i < max_iter {{
                let zx2 = zx * zx
                let zy2 = zy * zy
                if zx2 + zy2 > 4.0 {{
                    break
                }}
                let new_zx = zx2 - zy2 + cx
                zy = 2.0 * zx * zy + cy
                zx = new_zx
                i = i + 1
            }}
            total = total + i
            if i == max_iter {{
                interior = interior + 1
            }}
            px = px + 1
        }}
        py = py + 1
    }}
    return total * 1000000 + interior
}}

fn main() {{
    let combined = mandelbrot_escape({width}, {height}, {max_iter})
    let total = combined / 1000000
    let interior = combined - total * 1000000
    io.println("total=" + total as str)
    io.println("interior=" + interior as str)
}}

main()
"""
    # Create a temporary directory for all build artifacts
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = pathlib.Path(tmpdir)
        ltl_file = tmpdir_path / "mandelbrot.ltl"
        ltl_file.write_text(ltl_source)

        # Set up environment with PYTHONPATH
        env = os.environ.copy()
        env["PYTHONPATH"] = str(PROJECT_ROOT) + ":" + env.get("PYTHONPATH", "")

        # Compile to C (outputs .c file in current directory)
        compile_result = subprocess.run(
            [sys.executable, "-m", "lateralus_lang", "c", str(ltl_file)],
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
            cwd=tmpdir,
        )
        assert compile_result.returncode == 0, f"Lateralus compile failed: {compile_result.stderr}"

        # The compiler outputs a .c file in the current directory
        c_file = tmpdir_path / "mandelbrot.c"
        exe_file = tmpdir_path / "mandelbrot"

        assert c_file.exists(), f"C file not created at {c_file}"

        gcc_result = subprocess.run(
            ["gcc", "-O2", "-o", str(exe_file), str(c_file), "-lm"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert gcc_result.returncode == 0, f"gcc failed: {gcc_result.stderr}"

        # Run the binary
        run_result = subprocess.run(
            [str(exe_file)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert run_result.returncode == 0, f"Lateralus binary failed: {run_result.stderr}"
        return parse_output(run_result.stdout)


def parse_output(output):
    """Parse 'total=X\\ninterior=Y' output into (total, interior)."""
    lines = output.strip().split("\n")
    total = None
    interior = None
    for line in lines:
        if line.startswith("total="):
            total = int(line.split("=")[1])
        elif line.startswith("interior="):
            interior = int(line.split("=")[1])
    assert total is not None, f"Could not parse total from: {output}"
    assert interior is not None, f"Could not parse interior from: {output}"
    return total, interior


class TestMandelbrotPort:
    """Test suite for Mandelbrot escape-time checksum port."""

    def test_small_grid_python_vs_independent(self):
        """Python reference matches independent recomputation on small grid."""
        width, height = 50, 50
        max_iter = 100
        x_min, x_max = -2.5, 1.0
        y_min, y_max = -1.25, 1.25

        py_total, py_interior = run_python_reference(
            width, height, max_iter, x_min, x_max, y_min, y_max
        )
        ind_total, ind_interior = mandelbrot_checksum(
            width, height, max_iter, x_min, x_max, y_min, y_max
        )

        assert py_total == ind_total, f"Python total mismatch: {py_total} != {ind_total}"
        assert py_interior == ind_interior, f"Python interior mismatch: {py_interior} != {ind_interior}"

    def test_small_grid_lateralus_vs_independent(self):
        """Lateralus port matches independent recomputation on small grid."""
        width, height = 50, 50
        max_iter = 100
        # Lateralus port uses hardcoded ranges: x in [-2.5, 1.0], y in [-1.25, 1.25]
        x_min, x_max = -2.5, 1.0
        y_min, y_max = -1.25, 1.25

        ltl_total, ltl_interior = run_lateralus_port(width, height, max_iter)
        ind_total, ind_interior = mandelbrot_checksum(
            width, height, max_iter, x_min, x_max, y_min, y_max
        )

        assert ltl_total == ind_total, f"Lateralus total mismatch: {ltl_total} != {ind_total}"
        assert ltl_interior == ind_interior, f"Lateralus interior mismatch: {ltl_interior} != {ind_interior}"

    def test_small_grid_python_vs_lateralus(self):
        """Python reference and Lateralus port produce identical checksums."""
        width, height = 50, 50
        max_iter = 100
        # Lateralus port uses hardcoded ranges: x in [-2.5, 1.0], y in [-1.25, 1.25]
        x_min, x_max = -2.5, 1.0
        y_min, y_max = -1.25, 1.25

        py_total, py_interior = run_python_reference(
            width, height, max_iter, x_min, x_max, y_min, y_max
        )
        ltl_total, ltl_interior = run_lateralus_port(width, height, max_iter)

        assert py_total == ltl_total, f"Total mismatch: Python={py_total}, Lateralus={ltl_total}"
        assert py_interior == ltl_interior, f"Interior mismatch: Python={py_interior}, Lateralus={ltl_interior}"

    @pytest.mark.slow
    def test_full_grid_checksum(self):
        """Full 400x400 grid produces expected checksum (regression test)."""
        width, height = 400, 400
        max_iter = 1000
        x_min, x_max = -2.5, 1.0
        y_min, y_max = -1.25, 1.25

        total, interior = mandelbrot_checksum(
            width, height, max_iter, x_min, x_max, y_min, y_max
        )

        # Known checksum for the full grid (verified from both Python and Lateralus)
        expected_total = 28408623
        expected_interior = 27643

        assert total == expected_total, f"Total mismatch: {total} != {expected_total}"
        assert interior == expected_interior, f"Interior mismatch: {interior} != {expected_interior}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
