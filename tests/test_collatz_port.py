"""
tests/test_collatz_port.py  -  Collatz total-steps sum port tests
===========================================================================
Covers examples/collatz_port.ltl (Lateralus) against
examples/collatz_reference.py (Python reference):
  · Both targets (Python, C) compile without errors
  · Running the Python transpilation produces the exact reference output
"""
import contextlib
import io
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest

from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).parent.parent
LTL_PATH = ROOT / "examples" / "collatz_port.ltl"
PY_REFERENCE_PATH = ROOT / "examples" / "collatz_reference.py"

EXPECTED_OUTPUT = (
    "Limit: 100000\n"
    "Numbers processed: 100000\n"
    "Total steps: 10753840\n"
    "Max steps: 350 (at n = 77031)\n"
)

HAS_GCC = shutil.which("gcc") is not None


def compile_file(path, target=Target.PYTHON):
    src = path.read_text()
    return Compiler().compile_source(src, target=target, filename=path.name)


class TestCollatzPortCompiles:
    def test_compiles_to_python(self):
        r = compile_file(LTL_PATH, target=Target.PYTHON)
        assert r.ok, f"collatz_port.ltl failed (python): {r.errors[0].message if r.errors else '?'}"

    def test_compiles_to_c(self):
        r = compile_file(LTL_PATH, target=Target.C)
        assert r.ok, f"collatz_port.ltl failed (c): {r.errors[0].message if r.errors else '?'}"

    @pytest.mark.skipif(not HAS_GCC, reason="gcc not available")
    def test_c_output_passes_gcc_syntax_check(self):
        r = compile_file(LTL_PATH, target=Target.C)
        assert r.ok and r.c_src
        result = subprocess.run(
            ["gcc", "-fsyntax-only", "-std=c99", "-x", "c", "-"],
            input=r.c_src, capture_output=True, text=True,
        )
        assert result.returncode == 0, result.stderr


class TestCollatzPortOutput:
    def test_matches_python_reference(self):
        r = compile_file(LTL_PATH, target=Target.PYTHON)
        assert r.ok, f"Compile failed: {r.errors}"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(r.python_src, {"__builtins__": __builtins__})
        assert buf.getvalue() == EXPECTED_OUTPUT

    def test_python_reference_matches_expected(self):
        result = subprocess.run(
            [sys.executable, str(PY_REFERENCE_PATH)],
            capture_output=True, text=True, check=True,
        )
        assert result.stdout == EXPECTED_OUTPUT
