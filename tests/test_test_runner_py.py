"""
tests/test_test_runner_py.py ─  test_runner --py regression (#3011)
The CLI advertises --py as "Only run Python tests", but previously it emptied
the LTL list and never called find_python_tests, so a build using --py could
go green (exit 0) without executing any tests. Now --py discovers and runs
the Python test_* functions, so a failing test yields a failed suite (and a
nonzero exit via main()).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from lateralus_lang.test_runner import run_tests


def test_py_failing_test_reports_failure(tmp_path):
    # #3011 — a failing Python test must be reported as a failure.
    f = tmp_path / "test_red.py"
    f.write_text("def test_red():\n    raise AssertionError('red')\n")
    suite = run_tests(path=str(f), py_only=True)
    assert suite.total == 1
    assert suite.failed == 1
    assert not suite.all_passed


def test_py_passing_test_reports_pass(tmp_path):
    # #3011 — a passing Python test must be reported as passing.
    f = tmp_path / "test_ok.py"
    f.write_text("def test_ok():\n    assert 1 == 1\n")
    suite = run_tests(path=str(f), py_only=True)
    assert suite.total == 1
    assert suite.passed == 1
    assert suite.all_passed


def test_py_no_tests_still_zero(tmp_path):
    # #3011 — a directory with no test_*.py files still reports no tests.
    suite = run_tests(path=str(tmp_path), py_only=True)
    assert suite.total == 0
    assert suite.all_passed
