"""Compare the print-size reference and the C backend on the same input file."""
import argparse
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFERENCE = HERE / "reference/print_size.py"


def build(directory):
    source = HERE / "src/print_size.ltl"
    generated = directory / "print_size.c"
    binary = directory / "print_size"
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", source, "-o", generated],
                   cwd=HERE.parent, check=True)
    subprocess.run(["cc", "-O2", generated, "-lm", "-o", binary], check=True)
    return [str(binary)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for input and build files")
    parser.add_argument("--rows", type=int, default=100_000)
    parser.add_argument("--runs", type=int, default=7)
    args = parser.parse_args()
    if args.rows < 1 or args.runs < 1:
        parser.error("rows and runs must be positive")
    directory = args.directory.resolve()
    directory.mkdir()
    commands = {"python": [sys.executable, str(REFERENCE)], "native": build(directory)}
    dataset = directory / "dimensions.txt"
    rng = random.Random(2910)
    with dataset.open("w", encoding="ascii") as out:
        for _ in range(args.rows):
            print(rng.randint(3, 8192), rng.randint(3, 8192), file=out)

    times = {name: [] for name in commands}
    expected = None
    for i in range(args.runs + 1):
        order = list(commands) if i % 2 else list(reversed(commands))
        for name in order:
            with dataset.open("rb") as src:
                start = time.perf_counter()
                data = subprocess.check_output(commands[name], stdin=src, timeout=120)
                elapsed = time.perf_counter() - start
            if expected is None:
                expected = data
            if data != expected or data.count(b"\n") != args.rows + 1:
                raise SystemExit(f"{name}: output mismatch or truncated report")
            if i:
                times[name].append(elapsed)
    for name, samples in times.items():
        print(f"{name} median {statistics.median(samples):.6f}s", *map(lambda t: f"{t:.6f}", samples))
    ratio = statistics.median(times["python"]) / statistics.median(times["native"])
    print(f"{args.rows} rows, {len(expected)} identical bytes, speedup {ratio:.2f}x")


if __name__ == "__main__":
    main()
