import os
import subprocess
import sys
from pathlib import Path

def test_qgram_overlap_symmetry():
    # Prepare a temporary LTL source that imports the stdlib qgram module
    # and calls overlap with various arguments.
    calls = [
        'print(overlap("aaaa", "a", 1))',
        'print(overlap("a", "aaaa", 1))',
        'print(overlap("ab", "ac", 1))',
        'print(overlap("abc", "xyz", 1))',
    ]
    module = Path("stdlib/qgram.ltl").read_text(encoding="utf-8")
    source = "\n".join([module, *calls])

    # Run the Lateralus CLI with the source code via stdin.
    proc = subprocess.Popen(
        [sys.executable, "-m", "lateralus_lang", "run", "-"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env={**os.environ, "PYTHONPATH": str(Path.cwd())},
    )
    out, err = proc.communicate(source)
    assert proc.returncode == 0, f"CLI error: {err}"
    # Each call prints a number on its own line.
    results = [int(line) for line in out.strip().splitlines()]
    assert results == [1, 1, 1, 0]