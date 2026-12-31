import subprocess
import sys
from pathlib import Path


def test_min_max_normalize_accepts_distinct_values_with_a_small_range(tmp_path):
    root = Path(__file__).resolve().parents[1]
    module = (root / "stdlib" / "stats.ltl").read_text(encoding="utf-8")
    source = tmp_path / "normalize.ltl"
    source.write_text(
        module + "\nprintln(min_max_normalize([0.0, 2.5e-13, 5e-13]))\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(source)],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "[0.0, 0.5, 1.0]"
