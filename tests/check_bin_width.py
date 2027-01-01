"""Run from the repository root with python tests/check_bin_width.py."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
parts = ["stdlib/dict_encoding.ltl", "examples/bin_width.ltl"]
source = "\n".join((root / p).read_text(encoding="utf-8") for p in parts)
expected = """['B', 'A', 'C', 'D']
[0, 1, 0, 2, 3, 1, 3, 0]
2
3
['B', 'A', 'B', 'C', 'D', 'A', 'D', 'B', 'E']
1
1"""
with tempfile.TemporaryDirectory() as tmp:
    demo = Path(tmp) / "demo.ltl"
    demo.write_text(source, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(demo)],
        cwd=root, env=dict(os.environ, PYTHONPATH=str(root), PYTHONUTF8="1"),
        capture_output=True, text=True, encoding="utf-8", timeout=45,
    )
    if result.returncode or result.stderr.strip() or result.stdout.strip() != expected:
        raise SystemExit(f"Expected:\n{expected}\nGot:\n{result.stdout}\n{result.stderr}")
    print(result.stdout.strip())
    print("PASS: all seven output lines match")
