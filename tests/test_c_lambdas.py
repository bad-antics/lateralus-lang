"""C backend: lambdas, closures, and |> stages must build and produce the
same values as the Python backend.

Before the closure runtime landed, `lateralus c` emitted the literal NULL for
every lambda and a bare `map(...)` / `filter(...)` identifier for every
pipeline stage, so these programs failed at gcc even though `lateralus run`
printed the right answer.
"""
import shutil
import subprocess
import sys
import tempfile

import pytest

pytestmark = pytest.mark.skipif(shutil.which("gcc") is None, reason="gcc not available")

CASES = [
    ("map", """
fn main() {
    let xs = [1, 2, 3, 4]
    let ys = xs |> map(fn(x) x * x)
    println(ys as str)
}
main()
""", "[1, 4, 9, 16]"),

    ("filter", """
fn main() {
    let xs = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    let ev = xs |> filter(fn(x) x % 2 == 0)
    println(ev as str)
}
main()
""", "[2, 4, 6, 8, 10]"),

    ("reduce", """
fn main() {
    let xs = [1, 2, 3, 4, 5]
    let s = xs |> reduce(fn(acc, x) acc + x)
    println(s as str)
}
main()
""", "15"),

    ("closure_value", """
fn main() {
    let inc = fn(x) x + 1
    println(inc(41) as str)
}
main()
""", "42"),

    ("chained_pipeline", """
fn main() {
    let xs = [1, 2, 3, 4, 5]
    let r = xs |> map(fn(x) x * x) |> filter(fn(x) x > 4)
    println(r as str)
}
main()
""", "[9, 16, 25]"),
]


def _compile_and_run(src: str) -> str:
    from lateralus_lang.parser import parse
    from lateralus_lang.codegen.c import transpile_to_c

    c_src = transpile_to_c(parse(src))
    d = tempfile.mkdtemp(prefix="ltl_c_lambda_")
    c_path = f"{d}/prog.c"
    exe = f"{d}/prog"
    with open(c_path, "w") as fh:
        fh.write(c_src)
    build = subprocess.run(["gcc", "-O2", c_path, "-o", exe, "-lm"],
                           capture_output=True, text=True)
    assert build.returncode == 0, f"gcc failed:\n{build.stderr[-1200:]}"
    run = subprocess.run([exe], capture_output=True, text=True, timeout=30)
    assert run.returncode == 0, f"binary failed: {run.stderr}"
    return run.stdout.strip()


@pytest.mark.parametrize("name,src,expected", CASES)
def test_lambda_program_builds_and_runs(name, src, expected):
    assert _compile_and_run(src).splitlines()[-1] == expected


def test_repo_hello_example_builds():
    path = "examples/hello.ltl"
    src = open(path).read()
    out = _compile_and_run(src)
    assert "Squares > 4: [9, 16, 25]" in out
