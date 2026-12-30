import subprocess
import sys
from pathlib import Path
import pytest

from examples.snowpack import simulate_snowpack

def test_python_snowpack_reference():
    series = [
        (10.0, -2.0),
        (5.0, -1.0),
        (0.0, 4.0),
        (2.0, 0.5),
        (15.0, -5.0),
        (0.0, 8.0),
        (1.0, -1.0),
    ]
    peak, melt = simulate_snowpack(series)
    assert peak > 0.0
    assert melt > 0.0

def test_lateralus_snowpack_execution():
    ltl_path = Path(__file__).resolve().parent.parent / "examples" / "snowpack.ltl"
    if not ltl_path.exists():
        pytest.skip("snowpack.ltl not found")
    proc = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(ltl_path)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert "Peak snowpack:" in proc.stdout
    assert "Total melt:" in proc.stdout
