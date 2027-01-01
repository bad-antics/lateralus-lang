"""
tests/test_js_zip.py ─  JS backend zip truncation regression (#3041)
The JavaScript list builtin `zip` must truncate to the shortest input list
regardless of argument order, matching the Python backend (Python's zip).
Previously the JS helper iterated over the first list, so
zip([1, 2], [10]) produced 2 pairs (the second containing undefined) while
zip([10], [1, 2]) produced 1. End-to-end: the transpiled program is executed
with Node.js and compared against the Python backend. Skipped when Node is
absent.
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
class TestJSZipTruncation:
    """#3041 — zip() must truncate to the shortest list, both argument orders."""

    def test_zip_longer_first(self):
        src = "println(len(zip([1, 2], [10])))\n"
        assert _norm(_run_js(src)) == ["1"]
        assert _norm(_run_js(src)) == _norm(_run_py(src))

    def test_zip_longer_second(self):
        src = "println(len(zip([10], [1, 2])))\n"
        assert _norm(_run_js(src)) == ["1"]
        assert _norm(_run_js(src)) == _norm(_run_py(src))

    def test_zip_symmetric_lengths(self):
        a = "println(len(zip([1, 2, 3], [9, 8])))\n"
        b = "println(len(zip([9, 8], [1, 2, 3])))\n"
        assert _norm(_run_js(a)) == _norm(_run_js(b)) == ["2"]

    def test_zip_equal_length_values(self):
        src = "println(zip([1, 2], [3, 4]))\n"
        assert _normvals(_run_js(src)) == _normvals(_run_py(src))

    def test_zip_one_element_values(self):
        src = "println(zip([1, 2, 3], [9]))\n"
        assert _normvals(_run_js(src)) == _normvals(_run_py(src))
