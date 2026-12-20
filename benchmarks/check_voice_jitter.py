"""Run from the repository root with python benchmarks/check_voice_jitter.py."""
import itertools
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

from reference.voice_jitter import classify, simulate


def build(source, folder):
    program = folder / "test.ltl"
    program.write_text(source)
    c_file = folder / "test.c"
    executable = folder / "test"
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", program, "-o", c_file], check=True)
    subprocess.run(["cc", "-O2", c_file, "-lm", "-o", executable], check=True)
    return [executable]


def check_equal(label, actual, expected):
    # Benchmark results must be validated even under python -O.
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected}, got {actual}")


def verify(source, folder):
    calls, expected = [], []
    for a, b in itertools.product([-1, 59, 60, 61], repeat=2):
        copies = [x for x in (a, b) if x >= 0]
        status = int(min(copies) > 60) if copies else 2
        check_equal(f"copies {(a, b)}", classify(a, b, 60), status)
        name = f"s{len(expected)}"
        calls.append(f"let {name} = classify({a}, {b}, 60)")
        calls.append(f"println({name})")
        expected.append(status)
    # Small traces with hand-checked totals, including a gap ending at EOF.
    for args, totals in [((0, 60, 1), (0, 0, 0, 0)), ((3, 0, 1), (0, 3, 0, 3))]:
        check_equal(str(args), simulate(*args), totals)
        calls.append(f"simulate{args}")
        expected.extend(totals)
    for args in [(1, 0, 7), (500, 100, 0), (5000, 40, 19)]:
        calls.append(f"simulate{args}")
        expected.extend(simulate(*args))
    test = source.split("fn main()")[0] + "fn main() {\n" + "\n".join(calls) + "\n}\nmain()\n"
    output = subprocess.check_output(build(test, folder))
    check_equal("native cases", list(map(int, output.split())), expected)


def benchmark(native):
    commands = {"python": [sys.executable, "benchmarks/reference/voice_jitter.py"], "native": native}
    samples = {key: [] for key in commands}
    for trial in range(6):
        for key in list(commands)[::(-1 if trial % 2 else 1)]:
            start = time.perf_counter()
            output = subprocess.check_output(commands[key])
            elapsed = time.perf_counter() - start
            check_equal(key, list(map(int, output.split())), [610090, 339352, 50558, 9])
            if trial:
                samples[key].append(elapsed)
    for key, times in samples.items():
        print(key, "median seconds:", statistics.median(times), times)


if __name__ == "__main__":
    source = Path("benchmarks/src/voice_jitter.ltl").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        verify(source, Path(tmp))
        benchmark(build(source, Path(tmp)))
