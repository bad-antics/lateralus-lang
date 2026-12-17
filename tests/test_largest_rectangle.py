"""Regression tests for the largest-rectangle Rosetta example."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).parent.parent


def brute_force(heights):
    return max((min(heights[left:right]) * (right - left)
                for left in range(len(heights))
                for right in range(left + 1, len(heights) + 1)), default=0)


def test_largest_rectangle_matches_brute_force():
    source = (ROOT / "examples/rosetta/largest_rectangle.ltl").read_text()
    result = Compiler().compile_source(source, target=Target.PYTHON,
                                       filename="largest_rectangle.ltl")
    assert result.ok, [error.message for error in result.errors]
    namespace = {"__builtins__": __builtins__}
    exec(result.python_src, namespace)
    largest_rectangle = namespace["largest_rectangle"]
    cases = [[], [0], [2, 2, 2], [1, 2, 3, 4], [4, 3, 2, 1],
             [2, 1, 5, 6, 2, 3], [2, 4, 2, 1], [0, 1, 0, 3]]
    for heights in cases:
        assert largest_rectangle(heights) == brute_force(heights)
