"""
tests/test_squarefree_port.py  -  Squarefree counter port regression tests
===========================================================================
Covers the recurring $25 port bounty: a small Python reference program
(examples/squarefree_reference.py) and its native Lateralus port
(examples/squarefree_port.ltl). Both count squarefree positive integers
up to 500,000 via trial division and must agree on the pinned result:

    limit: 500000
    squarefree: 303958

Checks:
  - the Python reference script produces the pinned output
  - the port's logic is correct at small scale (fast, direct calls)
  - the port compiles to the Python backend and reproduces the pinned
    output end to end
  - the port compiles to native C99 and the gcc-built binary reproduces
    the pinned output end to end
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
REFERENCE = ROOT / "examples" / "squarefree_reference.py"
PORT = ROOT / "examples" / "squarefree_port.ltl"

LIMIT = 500_000
EXPECTED_COUNT = 303_958
PINNED_OUTPUT = f"limit: {LIMIT}\nsquarefree: {EXPECTED_COUNT}\n"

HAS_GCC = shutil.which("gcc") is not None
skip_no_gcc = pytest.mark.skipif(not HAS_GCC, reason="gcc not available")


def _compile_port(target):
    src = PORT.read_text()
    r = Compiler().compile_source(src, target=target, filename="squarefree_port.ltl")
    assert r.ok, f"Compile failed: {[e.message for e in r.errors[:5]]}"
    return r


# ===========================================================================
# Python reference
# ===========================================================================

class TestReferenceScript:
    def test_file_exists(self):
        assert REFERENCE.exists(), "examples/squarefree_reference.py not found"

    def test_pinned_output(self):
        result = subprocess.run(
            [sys.executable, str(REFERENCE)],
            capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, result.stderr
        assert result.stdout == PINNED_OUTPUT


# ===========================================================================
# Port: compiles cleanly on every targeted backend
# ===========================================================================

class TestPortCompiles:
    def test_file_exists(self):
        assert PORT.exists(), "examples/squarefree_port.ltl not found"

    def test_compiles_to_python(self):
        _compile_port(Target.PYTHON)

    def test_compiles_to_c(self):
        _compile_port(Target.C)


# ===========================================================================
# Port: logic correctness at small scale (fast, no 500,000-iteration run)
# ===========================================================================

@pytest.fixture(scope="module")
def module_ns():
    """Exec the transpiled port module without its trailing main() call,
    so small-scale checks don't pay for the full 500,000 run."""
    r = _compile_port(Target.PYTHON)
    src = r.python_src.rstrip()
    assert src.endswith("main()")
    src = src[: -len("main()")]
    ns = {"__builtins__": __builtins__}
    exec(src, ns)
    return ns


class TestPortLogic:
    @pytest.mark.parametrize("n,expected", [
        (1, True), (2, True), (3, True), (4, False), (8, False),
        (9, False), (10, True), (12, False), (18, False), (49, False),
    ])
    def test_is_squarefree(self, module_ns, n, expected):
        assert module_ns["is_squarefree"](n) is expected

    @pytest.mark.parametrize("limit,expected", [
        (1, 1), (10, 7), (100, 61), (1000, 608),
    ])
    def test_count_squarefree_small_scale(self, module_ns, limit, expected):
        assert module_ns["count_squarefree"](limit) == expected


# ===========================================================================
# Port: full end-to-end run via the Python backend
# ===========================================================================

class TestPortPythonBackend:
    def test_pinned_output(self):
        r = _compile_port(Target.PYTHON)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(r.python_src, {"__builtins__": __builtins__})
        assert buf.getvalue() == PINNED_OUTPUT


# ===========================================================================
# Port: full end-to-end run via the native C99 backend
# ===========================================================================

@skip_no_gcc
class TestPortC99Backend:
    def test_pinned_output(self, tmp_path):
        r = _compile_port(Target.C)
        c_file = tmp_path / "squarefree.c"
        c_file.write_text(r.c_src)
        binary = tmp_path / "squarefree"
        build = subprocess.run(
            ["gcc", "-std=c99", "-O2", "-o", str(binary), str(c_file), "-lm"],
            capture_output=True, text=True,
        )
        assert build.returncode == 0, build.stderr
        run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=30)
        assert run.returncode == 0, run.stderr
        assert run.stdout == PINNED_OUTPUT
