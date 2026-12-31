import subprocess
import sys


def test_python_percentile_extremes_and_integral_rank(tmp_path):
    program = tmp_path / "percentiles.ltl"
    program.write_text("""
fn main() {
    let samples = [-1.0e308, 1.0e308]
    println(percentile(samples, 0))
    println(percentile(samples, 25))
    println(percentile(samples, 50))
    println(percentile(samples, 75))
    println(percentile(samples, 100))
    println(percentile([-1.0e16] * 29 + [1.0] * 72, 29))
}
""", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(program)],
        capture_output=True, text=True, check=True,
    )
    assert list(map(float, result.stdout.split())) == [-1e308, -5e307, 0, 5e307, 1e308, 1]
