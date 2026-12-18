"""Usage: python3 check.py /path/to/native-binary (from this directory)."""

import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

from audit import audit, flagged

assert not flagged(0, 0)
assert flagged(1, 0)
assert flagged(100, 70) and not flagged(100, 71)
assert flagged(101, 70) and not flagged(101, 71)
assert audit([]) == (0, 0, 0, 0)
assert audit([(0, 0), (100, 70), (99, 69), (5, 7)]) == (2, 60, 30, 2)

expected = b"291597\n6311499098\n49910\n538675\n"
commands = [[sys.executable, "audit.py"], [str(Path(sys.argv[1]).resolve())]]
samples = [[], []]
for turn in range(12):
    for i in (turn % 2, 1 - turn % 2):
        start = time.perf_counter_ns()
        output = subprocess.check_output(commands[i], timeout=30)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        if output != expected:
            raise SystemExit(f"Mismatch on run {turn} for program {i}: {output!r}")
        if turn >= 2:
            samples[i].append(elapsed)

print("All outputs matched. Python", platform.python_version(), platform.machine())
for name, times in zip(("Python", "Native"), samples):
    print(name, "ms", *(round(ms, 3) for ms in times))
py, native = map(statistics.median, samples)
print(f"Median {py:.3f} ms Python, {native:.3f} ms native, {py / native:.2f}x")
