"""Exercise actual generated stdlib functions, including documented invalid inputs."""
from __future__ import annotations

import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REPO = Path(os.environ.get("LATERALUS_TUTORIAL_REPO", ROOT)).expanduser().resolve()
if not (REPO / "lateralus_lang/compiler.py").is_file():
    raise RuntimeError("Set LATERALUS_TUTORIAL_REPO to an external Lateralus checkout")
sys.path.insert(0, str(REPO))
from lateralus_lang.compiler import Compiler, Target


class StatsEdgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        result = Compiler().compile_source((REPO / "stdlib/stats.ltl").read_text(),
                                           target=Target.PYTHON)
        if not result.ok or result.python_src is None:
            raise AssertionError("Pinned stats module failed compilation")
        cls.ns = {"__name__": "candidate_stats"}
        exec(compile(result.python_src, "<actual-generated-stats>", "exec"), cls.ns)

    def test_sample_variance_uses_n_minus_one(self) -> None:
        self.assertEqual(self.ns["variance"]([1, 3]), 2.0)
        self.assertEqual(self.ns["variance"]([4, 4]), 0.0)

    def test_reference_vector(self) -> None:
        values = [2, 4, 4, 4, 5, 5, 7, 9]
        self.assertEqual(self.ns["mean"](values), 5.0)
        self.assertAlmostEqual(self.ns["variance"](values), 32 / 7)
        self.assertEqual(self.ns["range_val"](values), 7)
        self.assertEqual(self.ns["mode"](values), 4)

    def test_variance_matches_independent_python_reference(self) -> None:
        datasets = ([1, 3], [2, 4, 4, 4, 5, 5, 7, 9], [-8, -2, 1, 9],
                    [0.25, 0.5, 1.25, 2.0], [1000, 1001, 1004, 1008], [4, 4, 4])
        for values in datasets:
            with self.subTest(values=values):
                self.assertAlmostEqual(self.ns["variance"](values),
                                       statistics.variance(values), places=12)

    def test_native_lateralus_program_via_cli(self) -> None:
        source = ((REPO / "stdlib/stats.ltl").read_bytes() + b"\n" +
                  (ROOT / "tests/stdlib_stats_sample_variance.ltl").read_bytes())
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join(filter(None, (str(REPO), env.get("PYTHONPATH"))))
        with tempfile.TemporaryDirectory(prefix="lateralus-stats-test-") as directory:
            program = Path(directory) / "native_tests.ltl"
            program.write_bytes(source)
            result = subprocess.run([sys.executable, "-m", "lateralus_lang", "run", str(program)],
                                    cwd=REPO, env=env, capture_output=True, text=True,
                                    timeout=30, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "10 native assertions passed\n")

    def test_mean_rejects_empty(self) -> None:
        with self.assertRaisesRegex(ValueError, "mean of empty dataset"):
            self.ns["mean"]([])

    def test_variance_rejects_insufficient_data(self) -> None:
        for values in ([], [7]):
            with self.subTest(values=values):
                with self.assertRaisesRegex(ValueError, "at least 2"):
                    self.ns["variance"](values)

    def test_range_and_mode_reject_empty(self) -> None:
        for name in ("range_val", "mode"):
            with self.subTest(function=name):
                with self.assertRaises(ValueError):
                    self.ns[name]([])

    def test_mode_tie_uses_first_value(self) -> None:
        self.assertEqual(self.ns["mode"]([8, 7]), 8)
        self.assertEqual(self.ns["mode"]([7, 8]), 7)

    def test_normalize_negative_values_and_preserve_input(self) -> None:
        values = [-10, 0, 10]
        self.assertEqual(self.ns["min_max_normalize"](values), [0.0, 0.5, 1.0])
        self.assertEqual(values, [-10, 0, 10])

    def test_normalize_rejects_constant_and_empty(self) -> None:
        for values in ([9, 9], [9]):
            with self.subTest(values=values):
                with self.assertRaisesRegex(ValueError, "constant data"):
                    self.ns["min_max_normalize"](values)
        # Current upstream accesses data[0] before validating; document this limit.
        with self.assertRaises(IndexError):
            self.ns["min_max_normalize"]([])


if __name__ == "__main__":
    unittest.main(verbosity=2)
