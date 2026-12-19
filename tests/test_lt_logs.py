"""
tests/test_lt_logs.py  -  Regression tests for Observability Log Shipper CLI
===========================================================================
Verifies that `apps/lt_logs.ltl` executes cleanly and satisfies all
requirements of the `[bounty] lt-logs-shipper`:
  1. Multi-format ingest: logfmt, JSON, syslog RFC 5424
  2. Filtering DSL: field==val, field!=val, regex/substr, aho-corasick
  3. 1-minute time window rollups with level aggregation
  4. Output codecs: Parquet framing (PAR1) and compressed JSON lines
  5. Optional ChaCha20 encryption with 256-bit key
===========================================================================
"""
import os
import pathlib
import subprocess
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from lateralus_lang.compiler import Compiler, Target


class TestLtLogsShipper(unittest.TestCase):

    def test_lt_logs_compiles_to_python(self):
        """Verify apps/lt_logs.ltl compiles cleanly to Python target."""
        c = Compiler()
        res = c.compile_file(str(REPO_ROOT / "apps" / "lt_logs.ltl"), target=Target.PYTHON)
        self.assertTrue(res.ok, f"Compilation to Python failed with errors: {res.errors}")
        self.assertFalse(res.errors, f"Errors present: {res.errors}")

    def test_lt_logs_compiles_to_c(self):
        """Verify apps/lt_logs.ltl compiles cleanly to C99 target."""
        c = Compiler()
        res = c.compile_file(str(REPO_ROOT / "apps" / "lt_logs.ltl"), target=Target.C)
        self.assertTrue(res.ok, f"Compilation to C failed with errors: {res.errors}")
        self.assertFalse(res.errors, f"Errors present: {res.errors}")

    def test_lt_logs_self_test_execution(self):
        """Run `lateralus run apps/lt_logs.ltl` via CLI and assert all 4 self-tests pass."""
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO_ROOT)
        proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "bin" / "ltlc"), "run", str(REPO_ROOT / "apps" / "lt_logs.ltl")],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(REPO_ROOT)
        )
        self.assertEqual(proc.returncode, 0, f"Process exited with non-zero code {proc.returncode}\nSTDERR:\n{proc.stderr}\nSTDOUT:\n{proc.stdout}")
        self.assertIn("=== LATERALUS lt-logs-shipper Self-Test Suite ===", proc.stdout)
        self.assertIn("✓ ALL 4 OBSERVABILITY SHIPPER CHECKS PASSED!", proc.stdout)


if __name__ == "__main__":
    unittest.main()
