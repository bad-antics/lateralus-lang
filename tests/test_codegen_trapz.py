"""Regression coverage for the generated Python trapezoidal integrator."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_trapz_constant_does_not_overflow_when_panel_count_grows(tmp_path: Path) -> None:
    source = tmp_path / "trapz_constant.ltl"
    source.write_text(
        "fn constant(x: float) -> float {\n"
        "    return 1.0e306\n"
        "}\n"
        "fn main() {\n"
        "    println(trapz(constant, 0.0, 1.0, 1))\n"
        "    println(trapz(constant, 0.0, 1.0, 1000))\n"
        "}\n"
        "main()\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(source)],
        cwd=ROOT,
        env={"PYTHONPATH": str(ROOT)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["1e+306", "1e+306"]
