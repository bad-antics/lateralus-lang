"""Run with python check.py from this directory, with lateralus and cc on PATH."""

import itertools
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pairs import feasible


def realized(n):
    """Independent oracle: enumerate every simple graph on n labeled vertices."""
    edges = list(itertools.combinations(range(n), 2))
    profiles = set()
    for mask in range(1 << len(edges)):
        degree = [0] * n
        for bit, (a, b) in enumerate(edges):
            if mask & (1 << bit):
                degree[a] += 1
                degree[b] += 1
        profiles.add(tuple(sorted(degree, reverse=True)))
    return profiles


def verify(tmp):
    # Include the generated code unchanged to call its file-local predicate.
    harness = tmp / "oracle.c"
    harness.write_text("""#define main example_main
#include "pairs.c"
#undef main
int main(void) {
    for (int n = 2; n <= 6; ++n)
        for (int s = 1; s < n; ++s)
            for (int lo = 0; lo < n; ++lo)
                for (int hi = lo + 1; hi < n; ++hi)
                    printf("%d\\n", feasible(n, s, hi, lo));
    return 0;
}
""")
    subprocess.run(["cc", "-std=c99", "-O2", harness, "-o", tmp / "oracle"], check=True)
    actual = subprocess.check_output([tmp / "oracle"]).splitlines()
    expected = []
    for n in range(2, 7):
        possible = realized(n)
        for size in range(1, n):
            for low, high in itertools.combinations(range(n), 2):
                profile = (high,) * size + (low,) * (n - size)
                ok = profile in possible
                assert feasible(n, size, high, low) == ok, profile
                expected.append(b"1" if ok else b"0")
    assert actual == expected
    print(f"{len(expected)} profiles verified")


def benchmark(tmp):
    commands = [[sys.executable, "pairs.py"], [tmp / "pairs"]]
    times = [[], []]
    for trial in range(8):
        for i in (trial % 2, 1 - trial % 2):
            start = time.perf_counter()
            output = subprocess.check_output(commands[i])
            elapsed = time.perf_counter() - start
            assert output.splitlines() == [b"30", b"964", b"8912", b"76464"]
            if trial:
                times[i].append(elapsed)
    py, native = map(statistics.median, times)
    print(f"Median of 7: Python {py:.6f}s, Lateralus C {native:.6f}s, {py/native:.2f}x")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        source = tmp / "pairs.c"
        subprocess.run(["lateralus", "c", "pairs.ltl", "-o", source], check=True)
        subprocess.run(["cc", "-std=c99", "-O2", source, "-o", tmp / "pairs"], check=True)
        verify(tmp)
        benchmark(tmp)
