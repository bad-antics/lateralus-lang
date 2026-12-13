"""Build in a temporary directory and compare fresh processes, including startup."""

from pathlib import Path
from statistics import median
import os
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPECTED = [0, 0, 1, 0, 2, 0, 2, 2, 1, 6, 0, 5, 0, 2, 6, 5,
            507485, 1577374, 120849]


def measure(command):
    start = time.perf_counter()
    output = subprocess.check_output(command, cwd=ROOT)
    elapsed = time.perf_counter() - start
    if list(map(int, output.split())) != EXPECTED:
        raise ValueError(f"Unexpected output from {command}: {output!r}")
    return elapsed


def main():
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "sequence.c"
        binary = Path(tmp) / ("sequence.exe" if os.name == "nt" else "sequence")
        subprocess.run([sys.executable, "-X", "utf8", "-m", "lateralus_lang",
                        "c", HERE / "sequence.ltl", "-o", source],
                       cwd=ROOT, check=True)
        subprocess.run([os.getenv("CC", "gcc"), "-O2", "-std=gnu99",
                        source, "-o", binary, "-lm"], check=True)
        commands = [[sys.executable, HERE / "reference.py"], [binary]]
        for command in commands:
            measure(command)
        samples = [[], []]
        for trial in range(7):
            for i in ((0, 1) if trial % 2 == 0 else (1, 0)):
                samples[i].append(measure(commands[i]))
        python, native = map(median, samples)
        print(f"Python {python:.6f}s, native {native:.6f}s, {python/native:.2f}x")


if __name__ == "__main__":
    main()
