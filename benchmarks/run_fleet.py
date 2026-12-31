"""Compare the native and CPython fleets. Run from the repository root."""

import statistics
import subprocess
import sys
from time import perf_counter

from benchmarks.run_benchmarks import REF, build_c99


def main() -> None:
    """Build once and compare the full output on every warmup and timed run."""
    commands = {
        "CPython": [sys.executable, str(REF / "fleet.py")],
        "Lateralus C99": [str(build_c99("fleet"))],
    }
    samples = {name: [] for name in commands}
    expected = None
    warmups, runs = 2, 11
    for pair in range(warmups + runs):
        # Alternate the first process to limit bias from run order.
        for name in reversed(commands) if pair % 2 else commands:
            start = perf_counter()
            output = subprocess.check_output(commands[name], timeout=120)
            elapsed = perf_counter() - start
            if expected is None:
                expected = output
            if output != expected or len(output.splitlines()) != 2 * 16_384:
                raise SystemExit(f"Unexpected {name} output on pair {pair + 1}")
            if pair >= warmups:
                samples[name].append(elapsed * 1000)

    print(f"16,384 matching plans per run, {warmups} warmups, {runs} timed pairs")
    for name, times in samples.items():
        print(f"{name} (ms):", " ".join(f"{ms:.3f}" for ms in times))
        print(f"Median: {statistics.median(times):.3f} ms")
    speedup = statistics.median(samples["CPython"]) / statistics.median(samples["Lateralus C99"])
    print(f"Native speedup: {speedup:.2f}x")


if __name__ == "__main__":
    main()
