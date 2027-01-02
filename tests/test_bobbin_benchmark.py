"""Test bobbin benchmark - Python and Lateralus implementations."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from lateralus_lang.compiler import Compiler, Target


def test_bobbin_compiles():
    """Test that bobbin.ltl compiles successfully."""
    compiler = Compiler()
    result = compiler.compile_file("benchmarks/src/bobbin.ltl", target=Target.PYTHON)
    assert result.ok, f"Compilation failed: {result.errors}"


def test_bobbin_runs():
    """Test that bobbin.ltl produces expected output."""
    import subprocess
    import os
    
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).parent.parent)
    
    # Run Lateralus version
    result_ltl = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", "benchmarks/src/bobbin.ltl"],
        capture_output=True,
        text=True,
        env=env,
        cwd=Path(__file__).parent.parent,
    )
    assert result_ltl.returncode == 0, f"Lateralus run failed: {result_ltl.stderr}"
    
    # Run Python version
    result_py = subprocess.run(
        [sys.executable, "benchmarks/reference/bobbin.py"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent,
    )
    assert result_py.returncode == 0, f"Python run failed: {result_py.stderr}"
    
    # Compare outputs
    assert result_ltl.stdout == result_py.stdout, (
        f"Outputs differ:\nLateralus:\n{result_ltl.stdout}\nPython:\n{result_py.stdout}"
    )


def test_bobbin_logic():
    """Test the bobbin tracking logic directly."""
    sys.path.insert(0, str(Path(__file__).parent.parent / "benchmarks" / "reference"))
    from bobbin import track_bobbins
    
    # Test case 1: Simple case - all seams fit on one bobbin
    seams = [200, 150, 300]
    result = track_bobbins(seams, bobbin_capacity=1000, tail_allowance=100)
    assert result["bobbin_changes"] == 0
    assert result["discarded_thread"] == 0
    assert result["remaining_thread"] == 50  # 1000 - (200+100) - (150+100) - (300+100) = 50
    
    # Test case 2: Multiple bobbin changes
    seams = [200, 150, 300, 100, 250]
    result = track_bobbins(seams, bobbin_capacity=500, tail_allowance=100)
    # Seam 0: 300mm, remaining=200
    # Seam 1: 250mm > 200, change bobbin, discarded=200, remaining=250
    # Seam 2: 400mm > 250, change bobbin, discarded=250, remaining=100
    # Seam 3: 200mm > 100, change bobbin, discarded=100, remaining=300
    # Seam 4: 350mm > 300, change bobbin, discarded=300, remaining=150
    assert result["bobbin_changes"] == 4
    assert result["discarded_thread"] == 850  # 200 + 250 + 100 + 300
    assert result["remaining_thread"] == 150
    
    # Test case 3: Seam too long
    seams = [600]
    result = track_bobbins(seams, bobbin_capacity=500, tail_allowance=100)
    assert len(result["errors"]) == 1
    assert "exceeds bobbin capacity" in result["errors"][0]
