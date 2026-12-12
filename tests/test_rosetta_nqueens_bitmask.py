"""
tests/test_rosetta_nqueens_bitmask.py — N-Queens bitmask port tests
===========================================================================
Covers the `examples/nqueens_port.ltl` native port of
`examples/nqueens_reference.py` (bounty: port-nqueens-bitmask, issue #1758).

Verifies:
  * The bitmask algorithm produces the known OEIS A000170 solution counts.
  * `lateralus run` (tree-walking / Python-target interpreter) produces the
    expected output for the shipped example.
  * `lateralus c` transpiles the example to valid C99 that gcc accepts and,
    when compiled, produces byte-identical output to the interpreter path.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest

from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "nqueens_port.ltl"
REFERENCE = ROOT / "examples" / "nqueens_reference.py"

# OEIS A000170: number of solutions to the N-Queens problem.
KNOWN_COUNTS = {1: 1, 2: 0, 3: 0, 4: 2, 5: 10, 6: 4, 7: 40, 8: 92,
                9: 352, 10: 724, 11: 2680, 12: 14200}

HAS_GCC = shutil.which("gcc") is not None


def _run_python_src(py_src: str) -> str:
    with tempfile.NamedTemporaryFile(suffix=".py", mode="w",
                                     delete=False, encoding="utf-8") as f:
        f.write(py_src)
        tmp_path = f.name
    try:
        proc = subprocess.run([sys.executable, tmp_path],
                              capture_output=True, text=True, timeout=60)
        assert proc.returncode == 0, proc.stderr
        return proc.stdout
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)


class TestExampleFilesExist:
    def test_reference_python_exists(self):
        assert REFERENCE.is_file()

    def test_ltl_port_exists(self):
        assert EXAMPLE.is_file()


class TestBitmaskCorrectness:
    """Verify the bitmask algorithm itself against known solution counts,
    independent of the hardcoded N=13 in the shipped example's main()."""

    def _harness_source(self) -> str:
        # Reuse solve()/count_solutions() from the shipped port, swap in a
        # harness main() that sweeps small N instead of the hardcoded N=13.
        lib_src = EXAMPLE.read_text(encoding="utf-8").split("fn main")[0]
        harness = """
fn main() -> int {
    let n: int = 1
    while n <= 12 {
        let n_str: str = str(n)
        let count_str: str = str(count_solutions(n))
        let line: str = n_str + ":" + count_str
        println(line)
        n = n + 1
    }
    return 0
}

main()
"""
        return lib_src + harness

    def test_known_solution_counts(self):
        r = Compiler().compile_source(self._harness_source(), target=Target.PYTHON,
                                      filename="<nqueens-harness>")
        assert r.ok, [e.message for e in r.errors[:3]]
        out = _run_python_src(r.python_src)
        got = {}
        for line in out.strip().splitlines():
            n_str, count_str = line.split(":")
            got[int(n_str)] = int(count_str)
        assert got == KNOWN_COUNTS


class TestInterpreterRun:
    def test_run_matches_reference(self):
        r = Compiler().compile_file(str(EXAMPLE), target=Target.PYTHON)
        assert r.ok, [e.message for e in r.errors[:3]]
        out = _run_python_src(r.python_src)
        assert out.strip() == "N=13 solutions: 73712"


class TestCBackend:
    def test_transpiles_to_valid_c(self):
        r = Compiler().compile_file(str(EXAMPLE), target=Target.C)
        assert r.ok, [e.message for e in r.errors[:3]]
        assert r.c_src is not None
        assert "solve" in r.c_src
        assert "count_solutions" in r.c_src

    @pytest.mark.skipif(not HAS_GCC, reason="gcc not available")
    def test_compiled_binary_matches_interpreter(self):
        r = Compiler().compile_file(str(EXAMPLE), target=Target.C)
        assert r.ok, [e.message for e in r.errors[:3]]
        with tempfile.TemporaryDirectory() as td:
            c_path = pathlib.Path(td) / "nqueens_port.c"
            bin_path = pathlib.Path(td) / "nqueens_port_bin"
            c_path.write_text(r.c_src, encoding="utf-8")
            build = subprocess.run(
                ["gcc", "-O2", "-std=c99", "-o", str(bin_path), str(c_path), "-lm"],
                capture_output=True, text=True,
            )
            assert build.returncode == 0, build.stderr
            run = subprocess.run([str(bin_path)], capture_output=True, text=True,
                                 timeout=30)
            assert run.returncode == 0
            assert run.stdout.strip() == "N=13 solutions: 73712"
