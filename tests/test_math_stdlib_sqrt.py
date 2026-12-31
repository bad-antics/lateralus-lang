import math
import subprocess
import sys
from pathlib import Path

import pytest


def test_sqrt_converges_at_small_and_large_scales(tmp_path):
    root = Path(__file__).resolve().parents[1]
    module = (root / "stdlib" / "math.ltl").read_text(encoding="utf-8")
    values = [0.0, 1e-320, 1e-24, 1e-8, 4.0, 1e308]
    source = tmp_path / "sqrt.ltl"
    calls = "".join(f"println(sqrt({value}))\n" for value in values)
    source.write_text(module + "\n" + calls, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(source)],
        cwd=root, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert [float(value) for value in result.stdout.splitlines()] == pytest.approx(
        [math.sqrt(value) for value in values], rel=1e-12, abs=0.0,
    )
