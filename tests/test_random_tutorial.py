"""Focused regression test for the stdlib.random tutorial bounty."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.compiler import Compiler, Target


def test_random_tutorial_vectors():
    root = pathlib.Path(__file__).parent.parent
    result = Compiler().compile_file(
        str(root / "tests" / "stdlib_random_tutorial.ltl"),
        target=Target.PYTHON,
    )
    assert result.ok, [str(error) for error in result.errors]
    assert result.python_src is not None

    namespace = {"__name__": "__main__"}
    exec(result.python_src, namespace)

    tests = namespace["_LATERALUS_TESTS"]
    assert len(tests) == 7
    for test in tests:
        test()


if __name__ == "__main__":
    test_random_tutorial_vectors()
    print("random tutorial vectors: 7/7 passed")
