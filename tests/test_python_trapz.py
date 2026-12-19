"""Regression coverage for trapz in generated Python."""
import os
from pathlib import Path
import subprocess
import sys

import pytest


def test_trapz_large_constant(tmp_path):
    root = Path(__file__).resolve().parents[1]
    source = tmp_path / "integration.ltl"
    source.write_text("""
fn constant(x: float) -> float {
    return 1.0e306
}
fn peak(x: float) -> float {
    if x == 0.5 { return 1.0e308 }
    return 0.0
}
fn linear(x: float) -> float {
    return x
}
fn main() {
    println(trapz(constant, 0.0, 1.0, 1))
    println(trapz(constant, 0.0, 1.0, 1000))
    println(trapz(constant, 1.0, 0.0, 1000))
    println(trapz(linear, 0.0, 2.0, 4))
    println(trapz(peak, 0.0, 1.0, 2))
}
""", encoding="utf-8")
    output = subprocess.check_output(
        [sys.executable, "-m", "lateralus_lang", "run", str(source)],
        cwd=root, env={**os.environ, "PYTHONPATH": str(root)}, text=True,
    )
    assert list(map(float, output.splitlines())) == pytest.approx(
        [1e306, 1e306, -1e306, 2.0, 5e307], rel=1e-12
    )
