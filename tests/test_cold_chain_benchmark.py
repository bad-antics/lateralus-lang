"""
tests/test_cold_chain_benchmark.py
Tests for the cold-chain temperature excursion benchmark.
"""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
BENCH_SRC = ROOT / "benchmarks" / "src" / "cold_chain.ltl"
BENCH_REF = ROOT / "benchmarks" / "reference" / "cold_chain.py"


def test_cold_chain_lateralus_exists():
    """Verify the Lateralus benchmark file exists."""
    assert BENCH_SRC.exists(), f"Missing {BENCH_SRC}"


def test_cold_chain_python_exists():
    """Verify the Python reference implementation exists."""
    assert BENCH_REF.exists(), f"Missing {BENCH_REF}"


def test_cold_chain_python_output():
    """Run the Python reference and verify expected output."""
    result = subprocess.run(
        [sys.executable, str(BENCH_REF)],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, f"Python benchmark failed: {result.stderr}"
    
    lines = result.stdout.strip().split("\n")
    assert len(lines) == 5, f"Expected 5 test cases, got {len(lines)}"
    
    # Verify expected outputs
    assert "runs=2, longest=3, excess=15" in lines[0]
    assert "runs=1, longest=1, excess=1" in lines[1]
    assert "runs=2, longest=2, excess=14" in lines[2]
    assert "runs=1, longest=3, excess=9" in lines[3]
    assert "runs=0, longest=0, excess=0" in lines[4]


def test_cold_chain_lateralus_compiles():
    """Verify the Lateralus benchmark compiles to Python."""
    from lateralus_lang.compiler import Compiler, Target
    
    compiler = Compiler()
    result = compiler.compile_file(str(BENCH_SRC), target=Target.PYTHON)
    
    assert result.ok, f"Compilation failed: {result.errors}"
    assert result.python_src, "No Python source generated"


def test_cold_chain_lateralus_compiles_to_c():
    """Verify the Lateralus benchmark compiles to C."""
    from lateralus_lang.compiler import Compiler, Target
    
    compiler = Compiler()
    result = compiler.compile_file(str(BENCH_SRC), target=Target.C)
    
    assert result.ok, f"C compilation failed: {result.errors}"
    assert result.c_src, "No C source generated"


def test_cold_chain_lateralus_execution():
    """Compile and execute the Lateralus benchmark, verify output matches Python."""
    from lateralus_lang.compiler import Compiler, Target
    import io
    
    compiler = Compiler()
    result = compiler.compile_file(str(BENCH_SRC), target=Target.PYTHON)
    assert result.ok, f"Compilation failed: {result.errors}"
    
    # Execute the compiled Python code with proper globals
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()
    try:
        exec_globals = {}
        exec(result.python_src, exec_globals)
        output = sys.stdout.getvalue()
    finally:
        sys.stdout = old_stdout
    
    lines = output.strip().split("\n")
    assert len(lines) == 5, f"Expected 5 test cases, got {len(lines)}"
    
    # Verify expected outputs match Python reference
    assert "runs=2, longest=3, excess=15" in lines[0]
    assert "runs=1, longest=1, excess=1" in lines[1]
    assert "runs=2, longest=2, excess=14" in lines[2]
    assert "runs=1, longest=3, excess=9" in lines[3]
    assert "runs=0, longest=0, excess=0" in lines[4]


def test_cold_chain_output_matches_reference():
    """Verify Lateralus and Python produce identical output."""
    # Run Python reference
    py_result = subprocess.run(
        [sys.executable, str(BENCH_REF)],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert py_result.returncode == 0
    
    # Compile and run Lateralus
    from lateralus_lang.compiler import Compiler, Target
    import io
    
    compiler = Compiler()
    result = compiler.compile_file(str(BENCH_SRC), target=Target.PYTHON)
    assert result.ok
    
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()
    try:
        exec_globals = {}
        exec(result.python_src, exec_globals)
        ltl_output = sys.stdout.getvalue()
    finally:
        sys.stdout = old_stdout
    
    # Compare outputs
    assert ltl_output.strip() == py_result.stdout.strip(), \
        "Lateralus and Python outputs differ"


def test_cold_chain_in_benchmarks_list():
    """Verify cold_chain is registered in the benchmarks list."""
    from benchmarks.run_benchmarks import BENCHMARKS
    
    assert "cold_chain" in BENCHMARKS, \
        "cold_chain not found in BENCHMARKS list"
