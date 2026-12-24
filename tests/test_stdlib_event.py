"""Pinned behavior vectors for stdlib.event."""
from pathlib import Path
import contextlib
import io

from lateralus_lang.compiler import Compiler, Target


ROOT = Path(__file__).parent.parent


def run_ltl(source: str) -> str:
    result = Compiler().compile_source(
        source, target=Target.PYTHON, filename="event_vectors.ltl"
    )
    assert result.ok, [error.message for error in result.errors]
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        exec(result.python_src, {"__builtins__": __builtins__})
    return output.getvalue()


def test_event_once_and_persistent_listener_vectors():
    source = (ROOT / "stdlib" / "event.ltl").read_text(encoding="utf-8") + r"""
fn persistent(data) {
    println("persistent:" + data)
}

fn first_only(data) {
    println("once:" + data)
}

let emitter = new()
emitter = on(emitter, "job_done", persistent)
emitter = once(emitter, "job_done", first_only)
println("before:" + str(handler_count(emitter, "job_done")))
emitter = fire(emitter, "job_done", "A")
println("after_first:" + str(handler_count(emitter, "job_done")))
emitter = fire(emitter, "job_done", "B")
println("after_second:" + str(handler_count(emitter, "job_done")))
println("has:" + str(has_listeners(emitter, "job_done")))
emitter = fire(emitter, "missing", "ignored")
println("missing:" + str(handler_count(emitter, "missing")))
"""
    assert run_ltl(source) == (
        "before:2\n"
        "persistent:A\n"
        "once:A\n"
        "after_first:1\n"
        "persistent:B\n"
        "after_second:1\n"
        "has:True\n"
        "missing:0\n"
    )


def test_event_off_removes_only_the_selected_handler():
    source = (ROOT / "stdlib" / "event.ltl").read_text(encoding="utf-8") + r"""
fn alpha(data) { println("alpha:" + data) }
fn beta(data) { println("beta:" + data) }

let emitter = new()
emitter = on(emitter, "tick", alpha)
emitter = on(emitter, "tick", beta)
emitter = off(emitter, "tick", alpha)
println("count:" + str(handler_count(emitter, "tick")))
emitter = fire(emitter, "tick", "1")
"""
    assert run_ltl(source) == "count:1\nbeta:1\n"


def test_event_module_compiles():
    source = (ROOT / "stdlib" / "event.ltl").read_text(encoding="utf-8")
    result = Compiler().compile_source(source, target=Target.PYTHON, filename="event.ltl")
    assert result.ok, [error.message for error in result.errors]
