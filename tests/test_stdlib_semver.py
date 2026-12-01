import subprocess
import sys
import pytest

def test_is_valid_core_components(tmp_path):
    """
    Verify that `is_valid` correctly rejects a version string with a fourth
    numeric core component while accepting valid versions, including those
    with leading 'v' and build metadata.
    """
    script = tmp_path / "semver_check.ltl"
    script.write_text('''
println(is_valid("1.2.3"))
println(is_valid("1.2.3.4"))
println(is_valid("v1.2.3"))
println(is_valid("1.2.3+build.4"))
''')
    # Run the LTL script using the CLI.
    result = subprocess.run(
        [sys.executable, "bin/ltlc", "run", str(script)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"CLI failed: {result.stderr}"
    lines = [ln.strip() for ln in result.stdout.strip().splitlines() if ln.strip()]
    # Expected outputs: true, false, true, true
    assert lines[0] == "true"
    assert lines[1] == "false"
    assert lines[2] == "true"
    assert lines[3] == "true"