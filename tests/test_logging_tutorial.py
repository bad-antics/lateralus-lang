"""Check the tutorial against the real Lateralus logging implementation."""
from __future__ import annotations

import contextlib
import io
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import run_logging_tutorial as runner


class TestLoggingTutorial(unittest.TestCase):
    """Exercise the reader's example, documented behavior, and check command."""

    def test_example_matches_pinned_output(self) -> None:
        """The complete .ltl example produces the documented six lines."""
        result = runner.run_example(runner.EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout, runner.EXPECTED.read_text(encoding="utf-8"))

    def test_default_level_hides_debug_and_trace(self) -> None:
        """INFO is the default threshold, including contextual messages."""
        result = runner.run_example('''
trace("hidden trace")
debug("hidden debug")
log_ctx(DEBUG, "hidden context", [["id", "A101"]])
info("visible info")
''')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "[INFO] visible info\n")

    def test_conditional_warning_boundary(self) -> None:
        """Five items do not warn; six items do."""
        result = runner.run_example('''
log_if(5 > 5, WARN, "five items")
log_if(6 > 5, WARN, "six items")
''')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "[WARN] six items\n")

    def test_error_and_fatal_only_log_messages(self) -> None:
        """A severity label does not stop the program or raise an exception."""
        result = runner.run_example('''
error("bad order")
fatal("bad service")
info("still running")
''')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "[ERROR] bad order\n[FATAL] bad service\n[INFO] still running\n",
        )

    def test_tutorial_contains_exact_example_and_output(self) -> None:
        """Copying the published example gives readers the tested version."""
        doc = runner.ROOT / "docs" / "blog" / "logging-with-levels.ltlml"
        text = doc.read_text(encoding="utf-8")
        ltl_blocks = re.findall(r"```ltl\n(.*?)```", text, flags=re.DOTALL)
        output_blocks = re.findall(r"```text\n(.*?)```", text, flags=re.DOTALL)
        self.assertEqual(ltl_blocks, [runner.EXAMPLE.read_text(encoding="utf-8")])
        self.assertEqual(output_blocks, [runner.EXPECTED.read_text(encoding="utf-8")])

    def test_check_command_from_another_directory(self) -> None:
        """The runner locates the source and expected output from its own path."""
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(runner.ROOT / "scripts/run_logging_tutorial.py"), "--check"],
                cwd=directory,
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, runner.EXPECTED.read_text(encoding="utf-8"))
        self.assertIn("PASS: output matches", result.stderr)

    def test_check_command_rejects_wrong_expected_output(self) -> None:
        """A changed output cannot silently pass the reader's check command."""
        with tempfile.TemporaryDirectory() as directory:
            expected = Path(directory) / "wrong.txt"
            expected.write_text("wrong output\n", encoding="utf-8")
            with patch.object(runner, "EXPECTED", expected):
                with contextlib.redirect_stdout(io.StringIO()):
                    with contextlib.redirect_stderr(io.StringIO()) as errors:
                        exit_code = runner.main(["--check"])
        self.assertEqual(exit_code, 1)
        self.assertIn("--- expected", errors.getvalue())
        self.assertIn("+++ actual", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
