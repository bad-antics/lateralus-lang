"""Check both executables and compare wall time, including process startup."""

import argparse
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter


EXPECTED = [b"1", b"1", b"-4", b"99687", b"99595", b"105326441"]


def timed_run(command):
    start = perf_counter()
    output = subprocess.check_output(command)
    return output, perf_counter() - start


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--runs", type=int, default=7)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    commands = {
        "Python": [sys.executable, str(Path(__file__).with_name("reference.py"))],
        "Native": [str(args.executable.resolve())],
    }
    expected, _ = timed_run(commands["Python"])
    if expected.splitlines() != EXPECTED:
        raise SystemExit(f"Reference failed the pinned vector: {expected!r}")
    samples = {name: [] for name in commands}
    for trial in range(args.runs + 1):
        for name in (commands if trial % 2 == 0 else reversed(commands)):
            output, elapsed = timed_run(commands[name])
            if output != expected:
                raise SystemExit(f"{name} output differs from the reference: {output!r}")
            if trial:
                samples[name].append(elapsed)
    for name, times in samples.items():
        print(f"{name}: median {median(times):.5f} s over {len(times)} runs")
    print(f"Native speedup: {median(samples['Python']) / median(samples['Native']):.2f}x")


if __name__ == "__main__":
    main()
