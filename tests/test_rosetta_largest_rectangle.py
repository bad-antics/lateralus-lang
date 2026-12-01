from __future__ import annotations
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from examples.rosetta.largest_rectangle import largest_rectangle_area as py_solver
from lateralus_lang.compiler import Compiler, Target

def test_largest_rectangle_reference():
    test_cases = [
        ([], 0),
        ([5], 5),
        ([2, 1, 5, 6, 2, 3], 10),
        ([2, 4], 4),
        ([1, 2, 3, 4, 5], 9),
        ([5, 4, 3, 2, 1], 9),
    ]
    for tc, expected in test_cases:
        assert py_solver(tc) == expected

def test_largest_rectangle_lateralus_compiles():
    ltl_path = pathlib.Path(__file__).parent.parent / "examples" / "rosetta" / "largest_rectangle.ltl"
    src = ltl_path.read_text()
    compiler = Compiler()
    r = compiler.compile_source(src, target=Target.PYTHON, filename="largest_rectangle.ltl")
    assert r.ok, f"Compilation failed: {[e.message for e in r.errors]}"
    assert r.python_src is not None