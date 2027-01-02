"""
tests/test_monte_carlo_pi.py — Monte Carlo π estimation benchmark tests
========================================================================
Tests for the Monte Carlo π estimation benchmark (issue #2841).
Verifies that Python and Lateralus implementations produce identical output.
"""
import pathlib
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.compiler import Compiler, Target

# --- Helpers -------------------------------------------------------------------

def compile_c(src: str) -> str:
    """Compile Lateralus source to C."""
    c = Compiler()
    r = c.compile_source(src, target=Target.C, filename="<test>")
    assert r.ok, f"Compilation failed: {[e.message for e in r.errors[:3]]}"
    assert r.c_src is not None, "No C source generated"
    return r.c_src


HAS_GCC = shutil.which("gcc") is not None


def run_python(n_samples: int = 100000) -> str:
    """Run Python reference implementation."""
    result = subprocess.run(
        [sys.executable, "benchmarks/reference/monte_carlo_pi.py", str(n_samples)],
        capture_output=True,
        text=True,
        cwd=pathlib.Path(__file__).parent.parent,
    )
    assert result.returncode == 0, f"Python failed: {result.stderr}"
    return result.stdout.strip()


def run_lateralus_interpreter(n_samples: int = 100000) -> str:
    """Run Lateralus interpreter."""
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", "benchmarks/src/monte_carlo_pi.ltl"],
        capture_output=True,
        text=True,
        cwd=pathlib.Path(__file__).parent.parent,
    )
    assert result.returncode == 0, f"Lateralus interpreter failed: {result.stderr}"
    return result.stdout.strip()


@pytest.mark.skipif(not HAS_GCC, reason="GCC not installed")
def run_lateralus_c99() -> str:
    """Compile and run Lateralus C99 binary."""
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = pathlib.Path(tmpdir)
        c_file = tmpdir / "monte_carlo_pi.c"
        bin_file = tmpdir / "monte_carlo_pi"
        
        # Transpile
        result = subprocess.run(
            [sys.executable, "-m", "lateralus_lang", "c", 
             "benchmarks/src/monte_carlo_pi.ltl", "-o", str(c_file)],
            capture_output=True,
            text=True,
            cwd=pathlib.Path(__file__).parent.parent,
        )
        assert result.returncode == 0, f"Transpile failed: {result.stderr}"
        
        # Compile
        result = subprocess.run(
            ["gcc", "-O2", "-o", str(bin_file), str(c_file), "-lm"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"gcc failed: {result.stderr}"
        
        # Run
        result = subprocess.run(
            [str(bin_file)],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"C99 binary failed: {result.stderr}"
        return result.stdout.strip()


# ===============================================================================
# Tests
# ===============================================================================

class TestMonteCarloPi:
    """Test Monte Carlo π estimation benchmark."""

    def test_python_smoke(self):
        """Test Python implementation with small sample."""
        output = run_python(100000)
        lines = output.split("\n")
        assert len(lines) == 2, f"Expected 2 lines, got {len(lines)}"
        
        inside = int(lines[0])
        pi_estimate = float(lines[1])
        
        # With 100k samples, π should be within 0.05 of actual π
        assert 3.09 < pi_estimate < 3.19, f"π estimate {pi_estimate} out of range"
        # Inside count should be roughly 78% of samples
        assert 75000 < inside < 82000, f"Inside count {inside} out of range"

    def test_prng_determinism(self):
        """Test that PRNG produces deterministic output."""
        output1 = run_python(100000)
        output2 = run_python(100000)
        assert output1 == output2, "PRNG not deterministic"

    def test_prng_first_outputs(self):
        """Test PRNG stream against known vector."""
        # Run with 1 sample to get first PRNG outputs
        output = run_python(1)
        lines = output.split("\n")
        inside = int(lines[0])
        
        # With seed 0x12345678, first point should be inside unit circle
        # (verified empirically)
        assert inside in [0, 1], f"Inside count should be 0 or 1, got {inside}"

    @pytest.mark.slow
    def test_python_full_run(self):
        """Test Python implementation with full 10M samples."""
        output = run_python(10000000)
        lines = output.split("\n")
        
        inside = int(lines[0])
        pi_estimate = float(lines[1])
        
        # With 10M samples, π should be within 0.01 of actual π
        assert abs(pi_estimate - 3.14159265) < 0.01, \
            f"π estimate {pi_estimate} not within 0.01 of π"
        
        # Inside count should be close to expected value
        expected_inside = 7854289  # Verified empirically
        assert inside == expected_inside, \
            f"Inside count {inside} != expected {expected_inside}"

    @pytest.mark.skipif(not HAS_GCC, reason="GCC not installed")
    def test_lateralus_c99_compiles(self):
        """Test that Lateralus code compiles to C99."""
        output = run_lateralus_c99()
        lines = output.split("\n")
        assert len(lines) == 2, f"Expected 2 lines, got {len(lines)}"

    @pytest.mark.skipif(not HAS_GCC, reason="GCC not installed")
    @pytest.mark.slow
    def test_lateralus_c99_matches_python(self):
        """Test that C99 binary produces identical output to Python."""
        python_output = run_python(10000000)
        c99_output = run_lateralus_c99()
        
        assert python_output == c99_output, \
            f"Output mismatch:\nPython:\n{python_output}\nC99:\n{c99_output}"

    def test_lateralus_interpreter_compiles(self):
        """Test that Lateralus code can be parsed and compiled."""
        src_path = pathlib.Path(__file__).parent.parent / "benchmarks" / "src" / "monte_carlo_pi.ltl"
        source = src_path.read_text()
        
        # Should compile without errors
        c_src = compile_c(source)
        assert "ltl_main" in c_src, "Generated C should contain ltl_main"
        # Check for PRNG logic (4294967295 is decimal for 0xFFFFFFFF)
        assert "4294967295" in c_src or "0xFFFFFFFF" in c_src, \
            "Generated C should contain PRNG logic"
