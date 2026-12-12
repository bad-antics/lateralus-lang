"""
tests/test_csv_tutorial.py  -  Integration checks for the stdlib.csv tutorial
===========================================================================
The example vendors the csv module because the current CLI does not link
stdlib modules at runtime. These tests pin the vendored copy to the real
module file and run the example end to end, so any drift in stdlib/csv.ltl
is caught immediately.
"""
import pathlib
import re
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
STDLIB_CSV = REPO_ROOT / "stdlib" / "csv.ltl"
EXAMPLE = REPO_ROOT / "examples" / "csv_tutorial.ltl"

FUNCTIONS = ["parse", "parse_dict", "_parse_row", "generate", "generate_dict", "_escape_field"]


def _extract_function(source: str, name: str) -> str:
    m = re.search(rf"^(?:pub )?fn {re.escape(name)}\(", source, re.MULTILINE)
    assert m, f"function {name!r} not found"
    start = m.start()
    i = source.index("{", m.end())
    depth = 0
    in_string = in_comment = False
    while i < len(source):
        c = source[i]
        if in_comment:
            if c == "\n":
                in_comment = False
        elif in_string:
            if c == "\\":
                i += 1
            elif c == '"':
                in_string = False
        elif c == '"':
            in_string = True
        elif source.startswith("//", i):
            in_comment = True
            i += 1
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                body = source[start:i + 1]
                return re.sub(r"^pub fn", "fn", body, count=1)
        i += 1
    raise AssertionError(f"unbalanced braces in function {name!r}")


def test_vendored_functions_match_stdlib_csv():
    stdlib_src = STDLIB_CSV.read_text(encoding="utf-8")
    example_src = EXAMPLE.read_text(encoding="utf-8")
    for name in FUNCTIONS:
        assert _extract_function(example_src, name) == _extract_function(stdlib_src, name), (
            f"{name} in examples/csv_tutorial.ltl has drifted from stdlib/csv.ltl"
        )


def test_example_runs_end_to_end():
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "bin" / "ltlc"), "run", str(EXAMPLE)],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    assert "ALL CHECKS PASSED" in proc.stdout
