"""Regression tests for stdlib/ringbuf.ltl capacity handling.

A zero-capacity ring buffer is reachable through `new(0)` and through the
natural `from_list([])` "nothing queued yet" construction. It must stay
empty on writes rather than raising ZeroDivisionError, and `is_full` must
distinguish "holds capacity elements" from "can hold nothing".
"""

from __future__ import annotations

import contextlib
import io
import pathlib


from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).parent.parent
RINGBUF = ROOT / "stdlib" / "ringbuf.ltl"


def _run(body: str) -> str:
    """Compile ringbuf plus `body` as one program and return its stdout."""
    src = RINGBUF.read_text() + "\n" + body
    result = Compiler().compile_source(src, target=Target.PYTHON, filename="ringbuf_test.ltl")
    assert result.ok, f"compile failed: {[e.message for e in result.errors[:3]]}"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(result.python_src, {"__name__": "__main__"})
    return buf.getvalue()


def test_zero_capacity_push_does_not_crash():
    out = _run(
        """
let z = new(0)
z = push(z, "a")
z = push(z, "b")
println(str([count(z), capacity(z), is_empty(z)]))
"""
    )
    assert "[0, 0, True]" in out


def test_zero_capacity_is_not_full():
    out = _run(
        """
let z = new(0)
println(str([is_full(z), is_empty(z)]))
z = push(z, "a")
println(str([is_full(z), is_empty(z)]))
"""
    )
    assert "[False, True]" in out
    assert "[True, True]" not in out


def test_from_list_empty_is_the_reachable_zero_case():
    out = _run(
        """
let e = from_list([])
e = push(e, "first")
println(str([count(e), to_list(e)]))
"""
    )
    assert "[0, []]" in out


def test_negative_capacity_is_clamped():
    out = _run(
        """
let n = new(-2)
n = push(n, "x")
println(str([capacity(n), count(n), to_list(n)]))
"""
    )
    assert "[0, 0, []]" in out


def test_ordinary_capacity_still_evicts_oldest():
    out = _run(
        """
let c = new(3)
c = push(c, 1)
c = push(c, 2)
c = push(c, 3)
c = push(c, 4)
println(str([to_list(c), is_full(c), is_empty(c)]))
let p = pop(c)
println(str([p[0], count(p[1])]))
"""
    )
    assert "[2, 3, 4], True, False]" in out
    assert "[2, 2]" in out


def test_from_list_sizes_to_input():
    out = _run(
        """
let f = from_list([10, 20, 30])
println(str([capacity(f), count(f), to_list(f)]))
"""
    )
    assert "[3, 3, [10, 20, 30]]" in out
