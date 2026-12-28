"""Exercise the actual Lateralus interval source through the CLI."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class IntervalTests(unittest.TestCase):
    def test_closed_intervals(self):
        cases = [
            # left, right, contains, overlaps
            ((1, 5), (3, 7), False, True),
            ((1, 5), (6, 8), False, False),
            ((1, 5), (2, 4), True, True),
            ((1, 5), (1, 5), True, True),
            ((1, 5), (5, 8), False, True),
            ((1, 1), (1, 5), False, True),
            ((1, 5), (5, 5), True, True),
            ((-3, -1), (-1, 0), False, True),
        ]
        source = (ROOT / "stdlib/interval.ltl").read_text(encoding="utf-8")
        # The Python backend maps imports to Python modules. Compile the
        # library and driver together so the test uses the .ltl definitions.
        lines = [source, "fn main() {"]
        expected = []
        for left, right, contains, overlaps in cases:
            a, b = (f"new({float(x)}, {float(y)})" for x, y in (left, right))
            lines.extend([
                f"    println(contains({a}, {b}))",
                f"    println(contains({b}, {a}))",
                f"    println(overlap({a}, {b}))",
                f"    println(overlap({b}, {a}))",
            ])
            expected.extend([contains, right[0] <= left[0] and left[1] <= right[1], overlaps, overlaps])
        lines.append("}")
        with tempfile.TemporaryDirectory() as tmp:
            driver = Path(tmp) / "interval_test.ltl"
            driver.write_text("\n".join(lines), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "lateralus_lang", "run", str(driver)],
                cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT)},
                capture_output=True, text=True, timeout=30,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), list(map(str, expected)))
