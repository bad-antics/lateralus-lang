"""Execute generated C, rather than only inspecting generated source."""

import os
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from lateralus_lang.compiler import Compiler, Target

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def run_native(tmp_path):
    backend = os.environ.get("LATERALUS_NATIVE_BACKEND", "gcc" if shutil.which("gcc") else "docker")
    if backend not in ("docker", "gcc"):
        pytest.fail(f"Unknown native backend: {backend}")
    tool = "docker" if backend == "docker" else "gcc"
    if not shutil.which(tool):
        if "LATERALUS_NATIVE_BACKEND" in os.environ:
            pytest.fail(f"Requested native backend is unavailable: {tool}")
        pytest.skip("Native tests require Docker or GCC")

    def run(source):
        result = Compiler().compile_source(source, target=Target.C, filename="native_test.ltl")
        assert result.ok, result.errors
        c_file = tmp_path / "main.c"
        c_file.write_text(result.c_src, encoding="utf-8")
        if backend == "docker":
            command = [
                "docker", "run", "--rm", "--pull=never", "--network", "none", "--read-only",
                "--tmpfs", "/tmp:exec", "-v", f"{c_file}:/input.c:ro", "gcc:14",
                "sh", "-c", "gcc -O2 -std=c99 /input.c -lm -o /tmp/check && /tmp/check",
            ]
        else:
            binary = tmp_path / ("check.exe" if os.name == "nt" else "check")
            subprocess.run(["gcc", "-O2", "-std=c99", str(c_file), "-lm", "-o", str(binary)],
                           check=True, capture_output=True, text=True, timeout=60)
            command = [str(binary)]
        completed = subprocess.run(command, capture_output=True, text=True, timeout=90)
        assert completed.returncode == 0, completed.stderr
        return completed.stdout.splitlines()

    return run


@pytest.mark.parametrize("replacement", ["[1.5, 2.5]", "[1.5] * 2", "replacement", "numbers()"])
def test_reassignment_changes_native_element_type(run_native, replacement):
    source = f"""
fn numbers() -> list<float> {{ return [1.5, 2.5] }}
fn main() {{
    let replacement = [1.5, 2.5]
    let xs = [1, 2]
    xs = {replacement}
    println(xs[0])
}}
main()
"""
    assert run_native(source) == ["1.5"]


def test_native_pinned_example_and_benchmark_checksum(run_native):
    assert run_native((ROOT / "examples/wagner_whitin.ltl").read_text(encoding="utf-8")) == [
        "12", "16", "56750",
    ]


@pytest.mark.parametrize("body", [
    "let xs = [1.5]; if false { xs = [1] }; println(xs[0])",
    "let xs = [1.5]; while false { xs = [1] }; println(xs[0])",
    "let xs = [1]; let ys = xs; ys[0] = 1.5; println(xs[0])",
    "let xs = [1]; xs[0] = 1.5; println(xs[0])",
    "let xs = [1]; xs[0] += 0.5; println(xs[0])",
    "let xs = [1.5]; if false { let xs = [1] }; println(xs[0])",
    "let xs = [7]; xs[0] /= 2; println(xs[0])",
])
def test_unsupported_type_changes_report_error_instead_of_miscompiling(body):
    body = body.replace(";", "\n")
    result = Compiler().compile_source(f"fn main() {{\n{body}\n}}\nmain()", target=Target.C)
    assert not result.ok
    assert any("C backend does not support" in error.message for error in result.errors)


def test_native_solver_matches_independent_backward_oracle(run_native):
    rng = random.Random(1971)
    cases = [([], 8.0, 1.0), ([0, 0], 8.0, 1.0), ([1], 1e101, 0.0)]
    cases += [([rng.randrange(5) for _ in range(rng.randrange(1, 9))],
               rng.choice([0.0, 2.5, 8.0]), rng.choice([0.0, 0.5, 3.0])) for _ in range(40)]
    expected = []
    calls = []
    for demand, setup, holding in cases:
        best = [0.0] * (len(demand) + 1)
        for start in range(len(demand) - 1, -1, -1):
            quantity = carrying = 0
            candidates = []
            for end in range(start, len(demand)):
                quantity += demand[end]
                carrying += (end - start) * demand[end] * holding
                candidates.append((setup if quantity else 0.0) + carrying + best[end + 1])
            best[start] = min(candidates)
        expected.append(best[0])
        calls.append(f"println(minimum_cost({demand}, {setup!r}, {holding!r}))")
    source = (ROOT / "examples/wagner_whitin.ltl").read_text(encoding="utf-8")
    source = source.removesuffix("main()\n")
    source = source.replace("fn main()", "fn benchmark_main()")
    source += "\nfn main() {\n" + "\n".join(calls) + "\n}\nmain()\n"
    assert [float(line) for line in run_native(source)] == pytest.approx(expected)
