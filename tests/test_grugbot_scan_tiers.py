"""
tests/test_grugbot_scan_tiers.py — Validate the scan-tier tutorial against the real screener.

examples/grugbot_scan_tiers.ltl runs a verbatim copy of screen_input_complexity
because the v3.2.0 Python-backend runner cannot import stdlib .ltl modules yet.
These tests close that gap: they extract the implementation from
stdlib/grugbot/scanner.ltl at test time, splice it into the example driver, and
run the six pinned vectors through the real runner.
"""
import difflib
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.examples, pytest.mark.stdlib]

ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "stdlib/grugbot/scanner.ltl"
EXAMPLE = ROOT / "examples/grugbot_scan_tiers.ltl"
PINNED_COMMIT = "def37c4b324690ffb9f90bc90d54127b3456e979"
# sha256 of stdlib/grugbot/scanner.ltl at the pinned commit, and of the
# `sed -n '15,17p;246,261p'` extraction the verbatim copy mirrors. The
# tutorial's Version notes publish both values.
PINNED_FILE_SHA256 = "f5cced40a2b2408211f5637bf6b1d74ae8f5713ee087f66d7e7c6d747a0a483d"
PINNED_REGION_SHA256 = "17ccf095de005c399d97343304826dd03c6f4e3315ba655f75613de73a01923c"

BEGIN_MARKER = "// --- begin verbatim copy"
END_MARKER = "// --- end verbatim copy ---"

EXPECTED_TABLE = """\
=== grugbot.scanner.screen_input_complexity — pinned vectors ===
len   triples  score   expected  actual  result
9     0        1.35    1         1       PASS
10    0        1.50    2         2       PASS
29    0        4.35    2         2       PASS
30    0        4.50    3         3       PASS
10    2        4.50    3         3       PASS
0     3        n/a     1         1       PASS
all 6 vectors passed"""


def extract_implementation(source: str) -> str:
    lines = source.splitlines()
    try:
        const_start = next(i for i, line in enumerate(lines) if line.startswith("pub const TIER_CHEAP"))
        fn_start = next(i for i, line in enumerate(lines) if line.startswith("pub fn screen_input_complexity"))
    except StopIteration:
        raise AssertionError("TIER_* constants or screen_input_complexity not found in scanner.ltl")

    consts = lines[const_start:const_start + 3]
    assert consts[1].startswith("pub const TIER_MEDIUM"), "unexpected constant order in scanner.ltl"
    assert consts[2].startswith("pub const TIER_HIGH_RES"), "unexpected constant order in scanner.ltl"

    fn_lines = []
    for line in lines[fn_start:]:
        fn_lines.append(line)
        if line == "}":
            break
    else:
        raise AssertionError("unterminated screen_input_complexity in scanner.ltl")

    # The two source spans concatenate directly, mirroring
    # `sed -n '15,17p;246,261p'`: three constant lines immediately followed
    # by the function text, with no separator line. The example's verbatim
    # region must reproduce exactly this concatenation.
    return "\n".join(consts + fn_lines) + "\n"


def _marker_indices(example: str):
    lines = example.splitlines()
    try:
        begin = next(i for i, line in enumerate(lines) if line.startswith(BEGIN_MARKER))
        end = next(i for i, line in enumerate(lines) if line.startswith(END_MARKER))
    except StopIteration:
        raise AssertionError("verbatim-copy markers missing from examples/grugbot_scan_tiers.ltl")
    return lines, begin, end


def inline_copy(example: str) -> str:
    lines, begin, end = _marker_indices(example)
    return "\n".join(lines[begin + 1:end]) + "\n"


def splice(example: str, implementation: str) -> str:
    lines, begin, end = _marker_indices(example)
    body = lines[:begin + 1] + implementation.splitlines() + lines[end:]
    return "\n".join(body) + "\n"


def run_harness(tmp_path: Path, source: str) -> subprocess.CompletedProcess:
    harness = tmp_path / "grugbot_scan_tiers_harness.ltl"
    harness.write_text(source, encoding="utf-8")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(harness)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_inline_copy_matches_stdlib():
    implementation = extract_implementation(SCANNER.read_text(encoding="utf-8"))
    copy = inline_copy(EXAMPLE.read_text(encoding="utf-8"))
    if copy != implementation:
        diff = difflib.unified_diff(
            copy.splitlines(),
            implementation.splitlines(),
            "examples/grugbot_scan_tiers.ltl (verbatim region)",
            "stdlib/grugbot/scanner.ltl (extracted)",
            lineterm="",
        )
        pytest.fail("inline copy diverges from the extracted implementation:\n" + "\n".join(diff))


def test_pinned_content_hashes():
    """Git-object-independent pin; still runs in shallow clones without the commit."""
    source = SCANNER.read_text(encoding="utf-8")
    assert hashlib.sha256(source.encode("utf-8")).hexdigest() == PINNED_FILE_SHA256
    implementation = extract_implementation(source)
    assert hashlib.sha256(implementation.encode("utf-8")).hexdigest() == PINNED_REGION_SHA256


def test_pinned_vectors_against_real_screener(tmp_path):
    implementation = extract_implementation(SCANNER.read_text(encoding="utf-8"))
    harness = splice(EXAMPLE.read_text(encoding="utf-8"), implementation)
    proc = run_harness(tmp_path, harness)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip("\n") == EXPECTED_TABLE


def test_harness_tracks_threshold_changes(tmp_path):
    implementation = extract_implementation(SCANNER.read_text(encoding="utf-8"))
    # Whitespace-tolerant so a formatting-only change does not break the control.
    mutated, hits = re.subn(r"<\s*1\.5", "< 1.6", implementation, count=1)
    assert hits == 1, "expected exactly one 1.5 tier threshold in scanner.ltl"
    harness = splice(EXAMPLE.read_text(encoding="utf-8"), mutated)
    proc = run_harness(tmp_path, harness)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "10    0        1.50    2         1       FAIL" in proc.stdout
    assert "1 vector(s) FAILED" in proc.stdout


def test_pinned_commit_blob_matches_worktree():
    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=120
        )

    if git("cat-file", "-e", f"{PINNED_COMMIT}^{{commit}}").returncode != 0:
        pytest.skip(
            "pinned commit is not in the local object database (run: git fetch origin "
            + PINNED_COMMIT
            + "); pinned content hashes are still enforced by test_pinned_content_hashes"
        )

    pinned = git("show", f"{PINNED_COMMIT}:stdlib/grugbot/scanner.ltl")
    assert pinned.returncode == 0, pinned.stderr
    assert pinned.stdout == SCANNER.read_text(encoding="utf-8")
