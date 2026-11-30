import subprocess
import tempfile
import os

def _run_ltl(code: str):
    """Run a snippet of LTL code and return its stdout."""
    with tempfile.NamedTemporaryFile("w", suffix=".ltl", delete=False) as tf:
        tf.write('import "stdlib/semver.ltl"\n')
        tf.write(code)
        path = tf.name
    try:
        result = subprocess.run(
            ["python3", "bin/ltlc", "run", path],
            capture_output=True,
            text=True,
            check=False,
        )
        return result.stdout.strip(), result.returncode
    finally:
        os.unlink(path)

def test_is_valid():
    out, rc = _run_ltl(
        '''
        println(is_valid("1.2.3"))
        println(is_valid("1.2.3.4"))
        '''
    )
    assert rc == 0, f"LTL script exited with {rc}"
    lines = out.splitlines()
    assert lines[0] == "true", f"Expected true for 1.2.3, got {lines[0]}"
    assert lines[1] == "false", f"Expected false for 1.2.3.4, got {lines[1]}"