"""Check both Welford implementations, then optionally time their executables.

Build the native sample as documented in benchmarks/README.md. Pass the
resulting executable path here. No third-party packages are needed.
"""

import argparse
from pathlib import Path
import statistics
import subprocess
import sys
import time

# Lines for empty, singleton, constant, ramp, and synthetic signal:
# count, mean * 1e6, sample variance * 1e6, truncated towards zero.
EXPECTED = "\n".join(map(str, (
    0, 0, 0,
    1, 7_000_000, 0,
    4, 7_000_000, 0,
    3, 2_000_000, 1_000_000,
    600_000, -29_276, 1_396_082_379_936,
))) + "\n"


def verify(command: list[str]) -> None:
    result = subprocess.check_output(command, text=True)
    if result != EXPECTED:
        raise SystemExit(f"Unexpected output for {command[0]}:\n{result}")


def elapsed(command: list[str]) -> float:
    start = time.perf_counter()
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    return time.perf_counter() - start


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native_executable", type=Path)
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    reference = Path(__file__).with_name("reference") / "welford_sensor_monitor.py"
    commands = {
        "Python": [sys.executable, str(reference)],
        "Lateralus native": [str(args.native_executable.resolve())],
    }

    for command in commands.values():
        verify(command)
    print("Both implementations match all five pinned summaries.")

    if args.benchmark:
        timings: dict[str, list[float]] = {name: [] for name in commands}
        # Verification warmed both programs; alternate order to limit bias.
        names = list(commands)
        for iteration in range(9):
            for name in names if iteration % 2 == 0 else reversed(names):
                timings[name].append(elapsed(commands[name]))
        medians = {name: statistics.median(values) for name, values in timings.items()}
        for name, seconds in medians.items():
            print(f"{name}: {seconds * 1000:.2f} ms (median of 9)")
        print(f"Native speedup: {medians['Python'] / medians['Lateralus native']:.2f}x")


if __name__ == "__main__":
    main()
