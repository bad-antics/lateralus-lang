"""
tests/test_js_sort.py ─  JS backend numeric-sort regression (#3044)
The JavaScript list builtin `sort` with no comparator must order numbers
numerically (like the Python backend), not lexicographically by their
string form. Previously the JS helper passed `undefined` to
Array.sort, so sort([2, 10]) returned [10, 2]. End-to-end: the transpiled
program is executed with Node.js and compared against the Python backend.
Skipped when Node is absent.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest

from lateralus_lang.parser import parse
from lateralus_lang.codegen.javascript import transpile_to_js
from lateralus_lang.codegen.python import transpile_to_python

HAS_NODE = shutil.which("node") is not None
skip_no_node = pytest.mark.skipif(not HAS_NODE, reason="Node.js not installed")


def _run_js(src: str) -> str:
    code = transpile_to_js(src)
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", code],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, f"node failed: {proc.stderr}"
    return proc.stdout


def _run_py(src: str) -> str:
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        exec(transpile_to_python(parse(src)), {})
    return buf.getvalue()


def _norm(s: str) -> list:
    return [tok for tok in s.replace(" ", "").splitlines() if tok]


def _normvals(s: str) -> list:
    out = []
    for line in s.splitlines():
        line = line.replace(" ", "").replace("[", "").replace("]", "")
        line = line.replace("(", "").replace(")", "")
        if line:
            out.append(line)
    return out


@skip_no_node
@pytest.mark.e2e
class TestJSNumericSort:
    """#3044 — sort() with no comparator must be numeric, not string-based."""

    def test_first_of_sort_two_and_ten(self):
        src = "println(first(sort([2, 10])))\n"
        assert _norm(_run_js(src)) == _norm(_run_py(src))
        assert _norm(_run_js(src)) == ["2"]

    def test_sort_mixed_magnitudes_matches_python(self):
        src = "println(sort([10, 11, 2, 3]))\n"
        assert _normvals(_run_js(src)) == _normvals(_run_py(src))
        assert _normvals(_run_js(src)) == ["2,3,10,11"]

    def test_sort_descending_input(self):
        src = "println(sort([9, 8, 7, 6, 100, 5]))\n"
        assert _normvals(_run_js(src)) == _normvals(_run_py(src))

    def test_sort_single_and_empty(self):
        assert _norm(_run_js("println(sort([42]))\n")) == _norm(_run_py("println(sort([42]))\n"))
        assert _norm(_run_js("println(sort([]))\n")) == _norm(_run_py("println(sort([]))\n"))

    def test_sort_strings_still_orders(self):
        src = "println(sort([\"b\", \"a\", \"c\"]))\n"
        assert _norm(_run_js(src)) == _norm(_run_py(src))
