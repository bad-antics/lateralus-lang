import subprocess
import sys
from pathlib import Path


def test_histogram_with_finite_endpoints_and_an_overflowing_span(tmp_path):
    source = tmp_path / "histogram.ltl"
    source.write_text("println(histogram([-1e308, 0.0, 1e308], 2))\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(source)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "([1, 2], [-1e+308, 0.0, 1e+308])"
