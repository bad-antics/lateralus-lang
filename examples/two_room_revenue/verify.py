"""Check both CLIs against subset enumeration and time matched inputs."""

import argparse
import random
import statistics
import subprocess
import sys
import time
from itertools import combinations
from pathlib import Path


def encode(bookings):
    lines = [str(len(bookings)), *("%d %d %d" % row for row in bookings)]
    return ("\n".join(lines) + "\n").encode()


def exhaustive(bookings):
    best = 0
    for length in range(1, len(bookings) + 1):
        for selection in combinations(bookings, length):
            if all(sum(s <= t < e for s, e, _ in selection) <= 2 for t, _, _ in selection):
                best = max(best, sum(fee for _, _, fee in selection))
    return best


def generated(n, seed):
    rng = random.Random(seed)
    starts = sorted(rng.randrange(max(1, n // 2)) for _ in range(n))
    return [(s, s + rng.randint(1, 12), rng.randint(0, 1000)) for s in starts]


def checked_run(command, data):
    return int(subprocess.check_output(command, input=data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--bench", action="store_true")
    args = parser.parse_args()
    commands = [[sys.executable, str(Path(__file__).with_name("reference.py"))],
                [str(args.executable.resolve())]]
    cases = [[], [(0, 1, 8)], [(0, 2, 6), (0, 2, 6), (0, 2, 6)],
             [(0, 4, 9), (0, 8, 12), (2, 6, 11), (4, 8, 10)],
             [(i, i + 1, 10**9) for i in range(5)]]
    cases.extend(generated(i % 10, i) for i in range(40))
    for bookings in cases:
        expected = exhaustive(bookings)
        for command in commands:
            actual = checked_run(command, encode(bookings))
            if actual != expected:
                raise AssertionError((command, bookings, expected, actual))
    malformed = [b"", b"1025", b"1 0 1", b"0 9", b"1 0 0 2", b"1 0 1 -1",
                 b"1 0 1x 2", b"1 0 1 1000000001", b"2 2 3 1 1 3 2"]
    for data in malformed:
        for command in commands:
            if subprocess.run(command, input=data, capture_output=True).returncode == 0:
                raise AssertionError((command, data))
    print(f"{len(cases)} oracle cases and {len(malformed)} invalid inputs passed on both CLIs.")

    if args.bench:
        for n in (512, 1024):
            data = encode(generated(n, seed=203))
            expected = checked_run(commands[0], data)
            samples = [[], []]
            for trial in range(8):
                for idx in (trial % 2, 1 - trial % 2):
                    start = time.perf_counter()
                    actual = checked_run(commands[idx], data)
                    duration = time.perf_counter() - start
                    if actual != expected:
                        raise AssertionError((n, expected, actual))
                    if trial:
                        samples[idx].append(duration)
            py, native = map(statistics.median, samples)
            print(f"{n} requests, revenue {expected}, Python {py:.6f}s, "
                  f"native {native:.6f}s, speedup {py / native:.2f}x")


if __name__ == "__main__":
    main()
