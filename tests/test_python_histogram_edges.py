import subprocess
import sys
from pathlib import Path


def test_histogram_places_an_edge_value_in_the_upper_bin(tmp_path):
    source = tmp_path / "histogram.ltl"
    source.write_text(
        "println(histogram([1.0, 1.1999999999999997, 1.2, 2.0], 5)[0])\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(source)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "[2, 1, 0, 0, 1]"
