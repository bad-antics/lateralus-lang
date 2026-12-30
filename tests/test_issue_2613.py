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

def test_list_defaults_are_fresh_but_explicit_arguments_are_shared(tmp_path):
    result = run_source(tmp_path, """
fn invoice(amount, subtotal = [0]) {
    subtotal[0] = subtotal[0] + amount
    return subtotal[0]
}
println(invoice(120))
println(invoice(80))
let shared = [5]
println(invoice(10, shared))
println(invoice(20, shared))
""")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["120", "80", "15", "35"]
