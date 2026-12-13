"""Regression tests for the ring-buffer standard library."""

import contextlib
import io
from pathlib import Path

from lateralus_lang.compiler import Compiler, Target


ROOT = Path(__file__).parent.parent


def run_ringbuf(source: str) -> str:
    ringbuf = (ROOT / "stdlib" / "ringbuf.ltl").read_text()
    result = Compiler().compile_source(ringbuf + "\n" + source, target=Target.PYTHON)
    assert result.ok, result.errors
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        exec(result.python_src, {"__builtins__": __builtins__})
    return output.getvalue()


def test_zero_and_negative_capacity_are_safe():
    output = run_ringbuf(
        """
let zero = new(0)
zero = push(zero, "ignored")
let empty = from_list([])
empty = push(empty, "ignored")
let negative = new(-2)
negative = push(negative, "ignored")
println([capacity(zero), count(zero), is_empty(zero), is_full(zero), to_list(zero)])
println([capacity(empty), count(empty), to_list(empty)])
println([capacity(negative), count(negative), to_list(negative)])
"""
    )
    assert output.splitlines() == [
        "[0, 0, True, False, []]",
        "[0, 0, []]",
        "[0, 0, []]",
    ]


def test_positive_capacity_retains_ring_buffer_behavior():
    output = run_ringbuf(
        """
let buf = new(3)
buf = push(buf, 1)
buf = push(buf, 2)
println([capacity(buf), count(buf), to_list(buf), is_full(buf)])
"""
    )
    assert output == "[3, 2, [1, 2], False]\n"
