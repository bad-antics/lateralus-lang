"""Unit tests and cross-backend parity check for pid_controller_sim."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
LTL_FILE = HERE / "pid_controller_sim.ltl"
PY_FILE = HERE / "pid_controller_sim.py"

sys.path.insert(0, str(HERE))
import pid_controller_sim as pid  # noqa: E402


class TestPidControllerSim(unittest.TestCase):
    def test_div_trunc_matches_c_semantics(self) -> None:
        self.assertEqual(pid.div_trunc(7, 2), 3)
        self.assertEqual(pid.div_trunc(-7, 2), -3)
        self.assertEqual(pid.div_trunc(-6, 2), -3)
        self.assertEqual(pid.div_trunc(0, 5), 0)
        self.assertEqual(pid.div_trunc(-1, 1000), 0)

    def test_clamp(self) -> None:
        self.assertEqual(pid.clamp(-15, -10, 10), -10)
        self.assertEqual(pid.clamp(25, -10, 10), 10)
        self.assertEqual(pid.clamp(4, -10, 10), 4)

    def test_pinned_vectors(self) -> None:
        self.assertEqual(pid.simulate_pid(0, 100_000, 240, 35, 180, 50_000), 0)
        self.assertEqual(pid.simulate_pid(1000, 0, 240, 35, 180, 50_000), 0)
        self.assertEqual(pid.simulate_pid(1500, 0, 240, 35, 180, 50_000), 529_452_661)
        self.assertEqual(pid.simulate_pid(100, 100_000, 240, 35, 180, 50_000), 619_411_471)
        self.assertEqual(pid.simulate_pid(1500, 100_000, 240, 35, 180, 50_000), 155_961_966)
        self.assertEqual(pid.simulate_pid(4000, 100_000, 240, 35, 180, 50_000), 175_891_860)
        self.assertEqual(pid.simulate_pid(500, 100_000, 500, 100, 100, 10_000), 659_341_039)
        self.assertEqual(pid.simulate_pid(200_000, 100_000, 240, 35, 180, 50_000), 618_965_056)
        self.assertEqual(pid.simulate_pid(200_000, 80_000, 320, 50, 220, 40_000), 487_904_523)
        self.assertEqual(pid.simulate_pid(200_000, 120_000, 180, 25, 150, 60_000), 880_976_615)

    def test_disturbance_changes_zero_setpoint_state(self) -> None:
        before_pulse = pid.simulate_pid(1200, 0, 240, 35, 180, 50_000)
        after_pulse = pid.simulate_pid(1205, 0, 240, 35, 180, 50_000)
        self.assertEqual(before_pulse, 0)
        self.assertNotEqual(after_pulse, 0)

    def test_c99_parity_with_python(self) -> None:
        if shutil.which("gcc") is None:
            self.skipTest("gcc not installed")
        py_proc = subprocess.run(
            [sys.executable, str(PY_FILE)],
            capture_output=True,
            text=True,
            check=True,
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            c_out = tmp_path / "pid_controller_sim.c"
            exe_name = "pid_controller_sim.exe" if sys.platform == "win32" else "pid_controller_sim"
            bin_out = tmp_path / exe_name
            transpile = subprocess.run(
                [sys.executable, "-m", "lateralus_lang", "c", str(LTL_FILE), "-o", str(c_out)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(transpile.returncode, 0, transpile.stderr)
            compile_proc = subprocess.run(
                ["gcc", "-O2", "-std=c99", str(c_out), "-lm", "-o", str(bin_out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(compile_proc.returncode, 0, compile_proc.stderr)
            c_proc = subprocess.run(
                [str(bin_out)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(c_proc.stdout.strip(), py_proc.stdout.strip())
            self.assertEqual(c_proc.stdout.strip(), "618965056 487904523 880976615")


if __name__ == "__main__":
    unittest.main()
