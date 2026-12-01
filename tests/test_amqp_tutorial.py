"""Pinned test vectors for the stdlib/amqp tutorial (bounty claim #1433).

Companion to docs/blog/stdlib-amqp-tutorial.md and
examples/amqp_tutorial.ltl. Every expected byte list was produced by
running the example and cross-checked against an independent Python
reference implementation of the AMQP 0-9-1 framing rules.

Two of these tests run on current main. The two that execute Lateralus
code skip — they do not fail — while the stdlib-import bug fixed by
PR #1309 is still unmerged: on main `import amqp` either becomes a
Python `import amqp` (ModuleNotFoundError) or is silently dropped
(NameError). The skip reason says so, and the vectors were verified
against the #1309 branch.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = PROJECT_ROOT / "examples" / "amqp_tutorial.ltl"
TESTS_LTL = PROJECT_ROOT / "tests" / "stdlib_amqp_tutorial.ltl"
AMQP_LTL = PROJECT_ROOT / "stdlib" / "amqp.ltl"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from lateralus_lang.compiler import Compiler, Target  # noqa: E402

# Exact stdout of `python -m lateralus_lang run examples/amqp_tutorial.ltl`.
EXPECTED_OUTPUT = [
    "[65, 77, 81, 80, 0, 0, 9, 1]",
    "[1, 0, 0, 0, 0, 0, 36, 0, 10, 0, 11, 0, 0, 0, 0, 5, 80, 76, 65, 73, 78, 0, 0, 0, 12, 0, 103, 117, 101, 115, 116, 0, 103, 117, 101, 115, 116, 5, 101, 110, 95, 85, 83, 206]",
    "[1, 0, 0, 0, 0, 0, 8, 0, 10, 0, 40, 1, 47, 0, 0, 206]",
    "[1, 0, 1, 0, 0, 0, 5, 0, 20, 0, 10, 0, 206]",
    "[1, 0, 1, 0, 0, 0, 22, 0, 60, 0, 40, 0, 0, 4, 108, 111, 103, 115, 9, 97, 112, 112, 46, 101, 114, 114, 111, 114, 1, 206, 2, 0, 1, 0, 0, 0, 14, 0, 60, 0, 0, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0, 206, 3, 0, 1, 0, 0, 0, 10, 100, 98, 32, 116, 105, 109, 101, 111, 117, 116, 206]",
    "1",
    "1",
    "30",
    "2",
    "1",
    "22",
    "3",
    "1",
    "18",
    "['PLAIN', 6]",
    "['hello', 9]",
]

_IMPORT_PROBE = (
    "import amqp\n"
    "fn main() {\n"
    "    println(amqp.enc_u8(1))\n"
    "}\n"
)


def _run_lateralus(path: Path, timeout: int = 120) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(PROJECT_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(path)],
        capture_output=True, text=True, cwd=str(PROJECT_ROOT),
        timeout=timeout, env=env,
    )


def _stdlib_import_works(tmp_path: Path) -> bool:
    """True when `import amqp` actually binds the module.

    Returns False (instead of raising) only for the two signatures of
    the stdlib-import bug PR #1309 fixes; any other failure is real
    and propagates as an assertion error in the caller.
    """
    probe = tmp_path / "amqp_import_probe.ltl"
    probe.write_text(_IMPORT_PROBE, encoding="utf-8")
    proc = _run_lateralus(probe)
    if proc.returncode == 0 and proc.stdout.strip() == "[1]":
        return True
    if ("ModuleNotFoundError" in proc.stderr
            or "NameError: name 'amqp'" in proc.stderr):
        return False
    raise AssertionError(
        "amqp import probe failed in an unexpected way:\n" + proc.stderr)


def test_amqp_module_typechecks():
    result = Compiler().compile_file(str(AMQP_LTL), target=Target.CHECK)
    assert result.ok, [str(e) for e in result.errors]


def test_amqp_transpiled_has_no_channel_expr():
    # Regression test for the `channel` keyword collision fixed in
    # this PR: the parser reads a bare `channel` in expression
    # position as the v1.6 channel<T>(capacity) primitive, so the
    # original frame()/method_frame()/publish_frames() transpiled
    # `enc_u16(channel)` to `enc_u16(_Channel(0))` and died with
    # TypeError at runtime. The parameters are now spelled `chan`.
    result = Compiler().compile_file(str(AMQP_LTL), target=Target.PYTHON)
    assert result.ok, [str(e) for e in result.errors]
    assert "_Channel(" not in (result.python_src or "")


def test_amqp_tutorial_example_output(tmp_path):
    if not _stdlib_import_works(tmp_path):
        pytest.skip("stdlib import needs PR #1309 (unmerged on main)")
    proc = _run_lateralus(EXAMPLE)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == EXPECTED_OUTPUT


def test_amqp_tutorial_test_vectors(tmp_path):
    # Runs every `pub fn test_*() -> bool` in
    # tests/stdlib_amqp_tutorial.ltl through the compiler (the
    # `lateralus test` CLI is broken on main for all files, so the
    # vectors are driven from here instead).
    if not _stdlib_import_works(tmp_path):
        pytest.skip("stdlib import needs PR #1309 (unmerged on main)")
    src = TESTS_LTL.read_text(encoding="utf-8")
    fns = re.findall(r"pub fn (test_\w+)\(\)", src)
    assert fns, "no test_* functions found in tests/stdlib_amqp_tutorial.ltl"
    driver = src + "\nfn main() {\n"
    for fn in fns:
        driver += f"    println({fn}())\n"
    driver += "}\n"
    driver_path = tmp_path / "amqp_tutorial_tests.ltl"
    driver_path.write_text(driver, encoding="utf-8")
    proc = _run_lateralus(driver_path)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines == ["True"] * len(fns), proc.stdout
