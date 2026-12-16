"""Run the Lateralus logging tutorial against the actual stdlib source.

The Python backend does not load stdlib.logging from an import yet. Combine
that unchanged source with the .ltl example before compiling. No replacement
logger or compiler patches are used.
"""
from __future__ import annotations

import argparse
import difflib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "logging_with_levels.ltl"
EXPECTED = ROOT / "examples" / "logging_with_levels.expected.txt"
sys.path.insert(0, str(ROOT))

from lateralus_lang.compiler import Compiler, Target  # noqa: E402


def run_example(source: str) -> subprocess.CompletedProcess[str]:
    """Compile the real logging module plus a Lateralus example and run it."""
    logging_source = (ROOT / "stdlib" / "logging.ltl").read_text(encoding="utf-8")
    combined = logging_source + "\n\n" + source
    result = Compiler().compile_source(combined, "logging-tutorial.ltl", Target.PYTHON)
    if not result.ok or result.python_src is None:
        errors = "\n".join(error.message for error in result.errors)
        raise RuntimeError("Could not compile the logging example:\n" + errors)

    env = os.environ.copy()
    previous_path = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + previous_path if previous_path else "")
    env["PYTHONIOENCODING"] = "utf-8"
    with tempfile.TemporaryDirectory(prefix="ltl-logging-") as directory:
        program = Path(directory) / "logging_example.py"
        program.write_text(result.python_src, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(program)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            cwd=ROOT,
            timeout=15,
            check=False,
        )


def main(argv: list[str] | None = None) -> int:
    """Print example output and optionally check it against the pinned output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the fixed output")
    args = parser.parse_args(argv)
    try:
        result = run_example(EXAMPLE.read_text(encoding="utf-8"))
    except (RuntimeError, subprocess.TimeoutExpired) as error:
        print(str(error), file=sys.stderr)
        return 1
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    if result.returncode:
        return result.returncode
    if args.check:
        expected = EXPECTED.read_text(encoding="utf-8")
        if result.stdout != expected:
            diff = difflib.unified_diff(
                expected.splitlines(keepends=True),
                result.stdout.splitlines(keepends=True),
                fromfile="expected",
                tofile="actual",
            )
            sys.stderr.writelines(diff)
            return 1
        print("PASS: output matches examples/logging_with_levels.expected.txt", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
