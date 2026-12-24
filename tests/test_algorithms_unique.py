"""
tests/test_algorithms_unique.py  -  Regression tests for unique() on unhashable items
"""
import io
import pathlib
import sys
from contextlib import redirect_stdout

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.algorithms import sliding_window, unique
from lateralus_lang.compiler import Compiler, Target


def test_unique_keeps_first_occurrence_order_for_hashables():
    assert unique([3, 1, 3, 2, 1]) == [3, 1, 2]
    assert unique([]) == []
    assert unique(["a", "b", "a"]) == ["a", "b"]


def test_unique_accepts_windows_from_sliding_window():
    windows = sliding_window([1, 2, 1, 2], 2)
    assert windows == [[1, 2], [2, 1], [1, 2]]
    assert unique(windows) == [[1, 2], [2, 1]]


def test_unique_handles_nested_lists_and_dicts():
    assert unique([[1, [2]], [1, [2]], [1, [3]]]) == [[1, [2]], [1, [3]]]
    assert unique([{"a": 1}, {"a": 1}, {"a": 2}]) == [{"a": 1}, {"a": 2}]


def test_unique_does_not_mutate_input():
    items = [[1], [1]]
    assert unique(items) == [[1]]
    assert items == [[1], [1]]


def test_python_transpiler_unique_handles_lists():
    src = (
        'fn main() {\n'
        '    let items = [[1, 2], [2, 1], [1, 2]]\n'
        '    println(unique(items))\n'
        '}\n'
    )
    result = Compiler().compile_source(src, target=Target.PYTHON, filename="<test>")
    assert result.ok
    assert result.python_src is not None

    out = io.StringIO()
    with redirect_stdout(out):
        exec(compile(result.python_src, "<generated>", "exec"), {"__name__": "__main__"})
    assert out.getvalue().strip() == "[[1, 2], [2, 1]]"
