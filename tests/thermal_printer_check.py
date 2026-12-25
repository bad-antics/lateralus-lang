"""Run from the repository root with python tests/thermal_printer_check.py."""

import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def compile_native(source, binary):
    c_file = binary.with_suffix(".c")
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", source,
                    "-o", c_file], check=True)
    subprocess.run(["cc", "-O2", c_file, "-o", binary], check=True)


def check_edges(source, tmp):
    # Exercise the actual port functions with a small alternate entry point.
    functions, marker, _ = source.read_text().partition("fn main()")
    assert marker
    cases = tmp / "edges.ltl"
    cases.write_text(functions + """fn main() -> i64 {
    println(idle_ticks(216, 384, 96))
    println(idle_ticks(217, 384, 96))
    println(idle_ticks(312, 384, 96))
    println(idle_ticks(313, 384, 96))
    simulate(0)
    simulate(112)
    return simulate(128)
}
""")
    compile_native(cases, tmp / "edges")
    output = subprocess.check_output([tmp / "edges"]).splitlines()
    # The 16 blank rows drain the head without adding stalls.
    assert list(map(int, output)) == [
        0, 1, 1, 2,
        0, 0, 0, 0,
        23, 52, 597, 480,
        23, 52, 597, 0,
    ], output


def benchmark(source, tmp):
    binary = tmp / "printer"
    compile_native(source, binary)
    commands = [[sys.executable, source.with_suffix(".py")], [binary]]
    samples = [[], []]
    for run in range(8):
        for i in (run % 2, 1 - run % 2):
            start = time.perf_counter()
            output = subprocess.check_output(commands[i])
            elapsed = time.perf_counter() - start
            assert output == b"173945\n400895\n600\n0\n", output
            if run:  # Discard the first pair as warm-up.
                samples[i].append(elapsed)
    python, native = map(statistics.median, samples)
    print(f"Median of 7 runs: Python {python:.6f}s, native {native:.6f}s")
    print(f"Speedup: {python / native:.2f}x")


if __name__ == "__main__":
    port = Path("examples/thermal_printer.ltl")
    with tempfile.TemporaryDirectory() as folder:
        check_edges(port, Path(folder))
        benchmark(port, Path(folder))
