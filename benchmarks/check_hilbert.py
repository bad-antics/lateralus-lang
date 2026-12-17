"""Check and time the native Hilbert port. Run from the repository root."""

import statistics
import sys

from run_benchmarks import REF, build_c99, time_cmd


# Row-major offsets for each step on a 4x4 grid, then the 512x512 checksum.
EXPECTED = "0 1 5 4 8 12 13 9 10 14 15 11 7 6 2 3 43210".split()


def main():
    commands = {
        "Python": [sys.executable, str(REF / "hilbert.py")],
        "Native": [str(build_c99("hilbert"))],
    }
    samples = {name: [] for name in commands}
    for pair in range(8):
        # Warm up both programs once, then alternate which one goes first.
        for name in (commands if pair % 2 == 0 else reversed(commands)):
            elapsed, output = time_cmd(commands[name])
            if output.splitlines() != EXPECTED:
                raise SystemExit(f"{name} produced unexpected output:\n{output}")
            if pair:
                samples[name].append(elapsed)

    for name, times in samples.items():
        print(f"{name} median: {statistics.median(times):.4f} s (7 runs)")
    speedup = statistics.median(samples["Python"]) / statistics.median(samples["Native"])
    print(f"Native speedup: {speedup:.2f}x")


if __name__ == "__main__":
    main()
