"""Run in the example directory after compiling the native program."""
from pathlib import Path
from statistics import median
import subprocess
import sys
import time


def trial(command):
    start = time.perf_counter()
    result = subprocess.run(command, capture_output=True, check=True, timeout=60)
    return time.perf_counter() - start, result.stdout.split()


def main():
    expected = Path("expected.txt").read_bytes().split()
    assert len(expected) == 30
    commands = {"python": [sys.executable, "reference.py"], "native": ["./press"]}
    samples = {name: [] for name in commands}
    for i in range(8):
        names = list(commands)
        if i % 2:
            names.reverse()
        for name in names:
            seconds, output = trial(commands[name])
            if output != expected:
                raise SystemExit(f"Unexpected output from {name}")
            if i:
                samples[name].append(seconds)
    for name, values in samples.items():
        print(name, [round(v, 6) for v in values], "median", round(median(values), 6))
    print("Speed ratio", round(median(samples["python"]) / median(samples["native"]), 2))


if __name__ == "__main__":
    main()
