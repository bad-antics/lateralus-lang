"""Check the skid-patch port against wheel motion and benchmark verified output."""

import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
PORT = ROOT / "examples" / "ports" / "skid_patches"
DEFAULT = (40, 56, 12, 22, 250, 320)
CASES = [
    (48, 48, 16, 16, 300, 300),  # exact boundary
    (49, 49, 17, 17, 288, 289),
    (40, 40, 15, 16, 250, 250),  # reduced numerator is odd
    (40, 42, 16, 16, 100, 110),  # empty
    (0, 1, 1, 1, 1, 2),
    (10, 15, 0, 1, 1, 2),
    (10, 15, 1, 2, -1, 2),
    (2, 1, 1, 1, 1, 2),
    (1, 2, 2, 1, 1, 2),
    (1, 2, 1, 2, 2, 1),
    (1, 96, 1, 48, 0, 9600),  # all 4,608 pairs
]


def rotate(ring, cog, step):
    # Track wheel position in units of 1/(2*cog) of a revolution.
    positions = set()
    pos = 0
    while pos not in positions:
        positions.add(pos)
        pos = (pos + step * ring) % (2 * cog)
    return len(positions)


def expected(case):
    from fractions import Fraction

    a, b, c, d, low, high = case
    if not (1 <= a <= b and 1 <= c <= d and 0 <= low <= high):
        return "Invalid range\n"
    lines = ["ring,cog,one_foot,either_foot"]
    best = 0
    summary = "# No matching gears"
    for ring in range(a, b + 1):
        for cog in range(c, d + 1):
            ratio = Fraction(100 * ring, cog)
            if low <= ratio <= high:
                one, both = rotate(ring, cog, 2), rotate(ring, cog, 1)
                lines.append(f"{ring},{cog},{one},{both}")
                if both > best:
                    best = both
                    summary = f"# Best either-foot coverage: {ring}/{cog} ({both} spots)"
    return "\n".join([*lines, summary, ""])


def build(folder, cases=None):
    # For extra inputs change only the calls in the two entry points.
    py, ltl = PORT / "skid.py", PORT / "skid.ltl"
    if cases is not None:
        calls = "\n".join(f"    report{args}" for args in cases)
        for source in (py, ltl):
            text = source.read_text(encoding="utf-8")
            target = f"    report{DEFAULT}"
            if text.count(target) != 1:
                raise ValueError("Expected a single default report call")
            (folder / source.name).write_text(text.replace(target, calls), encoding="utf-8")
        py, ltl = folder / py.name, folder / ltl.name
    c_file = folder / "skid.c"
    binary = folder / ("skid.exe" if os.name == "nt" else "skid")
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", ltl, "-o", c_file],
                   cwd=ROOT, check=True, env={**os.environ, "PYTHONUTF8": "1"})
    cc = os.environ.get("CC") or shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        raise RuntimeError("Set CC to a C99 compiler or the Zig executable")
    command = [cc, "cc"] if Path(cc).stem.lower() == "zig" else [cc]
    subprocess.run([*command, "-std=c99", "-O2", c_file, "-o", binary, "-lm"], check=True)
    return [[sys.executable, py], [binary]]


class SkidTest(unittest.TestCase):
    def test_examples(self):
        self.assertIn("48,16,1,2\n", expected(DEFAULT))
        self.assertIn("49,17,17,34\n", expected(DEFAULT))

    @unittest.skipUnless(os.getenv("CC") or any(map(shutil.which, ("cc", "gcc", "clang"))),
                         "No C compiler available")
    def test_programs(self):
        with tempfile.TemporaryDirectory() as tmp:
            for cases in (None, CASES):
                reference = "".join(map(expected, cases or [DEFAULT]))
                for cmd in build(Path(tmp), cases):
                    output = subprocess.check_output(cmd, text=True, timeout=30)
                    self.assertEqual(output, reference)


def benchmark(cases=None):
    with tempfile.TemporaryDirectory() as tmp:
        commands = build(Path(tmp), cases)
        reference = "".join(map(expected, cases or [DEFAULT]))
        times = [[], []]
        for trial in range(12):
            for i in ((0, 1) if trial % 2 == 0 else (1, 0)):
                start = time.perf_counter_ns()
                output = subprocess.check_output(commands[i], timeout=30)
                elapsed = (time.perf_counter_ns() - start) / 1e6
                if output.decode("ascii").replace("\r\n", "\n") != reference:
                    raise ValueError("Output mismatch")
                if trial:
                    times[i].append(elapsed)
        for name, values in zip(("CPython", "Lateralus"), times):
            print(name, "ms", *(round(v, 3) for v in values))
        a, b = map(statistics.median, times)
        print(f"Median including startup: {a:.3f} ms vs {b:.3f} ms ({a/b:.2f}x)")


if __name__ == "__main__":
    if sys.argv[1:] == ["--benchmark"]:
        print("Default table")
        benchmark()
        print("Large sweep, ratio 3.00")
        benchmark([(1, 1500, 1, 1000, 300, 300)])
    else:
        unittest.main()
