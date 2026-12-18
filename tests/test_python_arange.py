"""End-exclusive ranges in the generated Python runtime."""

import sys

import pytest

from lateralus_lang import parse, transpile_to_python


@pytest.fixture(scope="module")
def arange():
    """Exercise the emitted helper, including its default step."""
    namespace = {}
    exec(transpile_to_python(parse("")), namespace)
    return namespace["arange"]


@pytest.fixture
def bounded_arange(arange):
    """Bound the formerly non-terminating cases even if the bug returns."""
    previous = sys.gettrace()
    remaining = 100

    def trace(frame, event, arg):
        nonlocal remaining
        if frame.f_code is not arange.__code__:
            return None
        if event == "line":
            remaining -= 1
            if remaining < 0:
                pytest.fail("arange failed to terminate")
        return trace

    try:
        sys.settrace(trace)
        yield arange
    finally:
        sys.settrace(previous)


@pytest.mark.parametrize(
    "args, expected",
    [
        ((1, 4), [1, 2, 3]),
        ((0, 5, 2), [0, 2, 4]),
        ((5, 0, -2), [5, 3, 1]),
        ((1.0, -0.5, -0.25), [1.0, 0.75, 0.5, 0.25, 0.0, -0.25]),
        ((2, 2, -1), []),
        ((3, 0, 1), []),
        ((0, 3, -1), []),
    ],
)
def test_arange_direction(bounded_arange, args, expected):
    assert bounded_arange(*args) == expected


@pytest.mark.parametrize("args", [(0, 2, 0), (2, 2, -0.0), (1e16, 1e16 + 4, 1)])
def test_arange_rejects_nonprogressing_steps(bounded_arange, args):
    with pytest.raises(ValueError, match="step"):
        bounded_arange(*args)


@pytest.mark.parametrize("args", [(0, 5, 1), (5, 0, -1)])
@pytest.mark.parametrize("index", [0, 1, 2], ids=["start", "stop", "step"])
@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), float("-inf")])
def test_arange_rejects_nonfinite_inputs(bounded_arange, args, index, invalid):
    values = list(args)
    values[index] = invalid
    with pytest.raises(ValueError, match="finite"):
        bounded_arange(*values)


def test_arange_keeps_large_integers_exact(bounded_arange):
    start = 10**400
    assert bounded_arange(start, start + 2, 1) == [start, start + 1]
