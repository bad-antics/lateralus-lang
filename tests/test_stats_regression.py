import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("predictors,responses", [([0, 1], [0, 2, 100]), ([0, 1], [0])])
def test_linear_regression_rejects_unpaired_inputs(tmp_path, predictors, responses):
    root = Path(__file__).resolve().parents[1]
    module = (root / "stdlib" / "stats.ltl").read_text(encoding="utf-8")
    source = tmp_path / "regression.ltl"
    source.write_text(
        module
        + "\nprintln(linear_regression([0, 1], [0, 2]))\n"
        + f"println(linear_regression({predictors}, {responses}))\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(source)],
        cwd=root, capture_output=True, text=True, timeout=30,
    )
    assert result.stdout.strip() == "[2.0, 0.0]"
    assert result.returncode != 0
    assert "ValueError: linear_regression: length mismatch" in result.stderr
