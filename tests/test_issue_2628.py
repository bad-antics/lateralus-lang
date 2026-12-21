import subprocess
import sys
from pathlib import Path

def run_source(tmp_path, source):
    path = tmp_path / "test.ltl"
    path.write_text(source, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(path)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=30,
    )

def test_block_callbacks_are_defined_before_control_flow_headers(tmp_path):
    result = run_source(tmp_path, """
for n in map([2, 3], fn(x) { let y = x * 2; return y }) {
    println(n)
}
if sum(map([2, 3], fn(x) { let y = x * 2; return y })) == 10 {
    println(10)
}
""")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["4", "6", "10"]
