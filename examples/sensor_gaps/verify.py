"""Check the hosted C port against fixed answers and time both executables."""

import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REFERENCE = [sys.executable, str(HERE / "reference.py")]
CASES = [
    (b"", b""),
    (b"0,42", b""),
    (b"0,1\n60,2\n120,3\n", b""),
    (b"15,2.5\r\n135,-1.0\r\n", b"75,1\n"),
    (b"0,a\n180,b\n240,c\n360,d", b"60,2\n300,1\n"),
    (b"000000000001,1\n999999999961,2\n", b"61,16666666665\n"),
]
INVALID = [b"60,1\n60,2", b"120,1\n0,2", b"0,1\n61,2", b"1,", b"bad,1",
           b"1,2,3", b"\n", b",1", b'1,"2"', b"1000000000000,x", b"0,a\r"]


def check(command: list[str]) -> None:
    for data, expected in CASES:
        actual = subprocess.run(command, input=data, capture_output=True, timeout=5, check=True)
        if actual.stdout != expected:
            raise AssertionError((command, data, actual.stdout, expected))
    for data in INVALID:
        actual = subprocess.run(command, input=data, capture_output=True, timeout=5)
        if actual.returncode != 1 or actual.stderr != b"invalid reading\n":
            raise AssertionError((command, data, actual))


def benchmark(native: list[str], data: Path) -> None:
    with data.open("wb") as stream:
        for i in range(250_000):
            if i % 997 not in (50, 51):
                stream.write(f"{i * 60},{i % 1000}\n".encode())
    commands = [REFERENCE, native]
    times = [[], []]
    expected = None
    for trial in range(8):
        for idx in ([0, 1] if trial % 2 == 0 else [1, 0]):
            with data.open("rb") as stream:
                start = time.perf_counter()
                result = subprocess.run(commands[idx], stdin=stream, capture_output=True,
                                        check=True, timeout=30)
                elapsed = time.perf_counter() - start
            if expected is None:
                expected = result.stdout
            if not expected or result.stdout != expected:
                raise AssertionError("benchmark output differs")
            if trial:
                times[idx].append(elapsed)
    py, port = map(statistics.median, times)
    print(f"{len(expected.splitlines())} gaps, identical output")
    print(f"Median wall time: Python {py:.6f}s, Lateralus {port:.6f}s, speedup {py/port:.2f}x")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "gaps.c"
        binary = Path(tmp) / "gaps"
        subprocess.run([sys.executable, "-m", "lateralus_lang", "c",
                        str(HERE / "sensor_gaps.ltl"), "-o", str(source)], cwd=ROOT, check=True)
        subprocess.run([os.getenv("CC", "cc"), "-O2", "-std=c99", str(source),
                        "-lm", "-o", str(binary)], check=True)
        for command in (REFERENCE, [str(binary)]):
            check(command)
        print(f"{len(CASES) + len(INVALID)} cases passed for both programs")
        benchmark([str(binary)], Path(tmp) / "samples.csv")


if __name__ == "__main__":
    main()
