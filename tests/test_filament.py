"""Check the filament benchmark against the high-water mark of extruder position."""

import shutil
import subprocess
import sys
from itertools import accumulate, product
from pathlib import Path

import pytest

from benchmarks.reference.filament import measure, move_at

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = "23599927\n20\n"


def test_split_recovery() -> None:
    assert measure([100, -30, 10, 25, -20]) == (105, 20)


def test_short_traces() -> None:
    for size in range(6):
        for moves in product(range(-2, 3), repeat=size):
            peak = max(accumulate(moves, initial=0))
            assert measure(moves) == (peak, peak - sum(moves)), moves


def test_reference_trace() -> None:
    position = peak = 0
    for i in range(1_000_000):
        position += move_at(i)
        peak = max(peak, position)
    assert f"{peak}\n{peak - position}\n" == EXPECTED
    output = subprocess.check_output(
        [sys.executable, "benchmarks/reference/filament.py"], cwd=ROOT, text=True
    )
    assert output == EXPECTED


@pytest.mark.skipif(shutil.which("cc") is None, reason="C compiler required")
def test_native_trace(tmp_path: Path) -> None:
    source = tmp_path / "filament.c"
    binary = tmp_path / "filament"
    subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "c", "benchmarks/src/filament.ltl", "-o", source],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(["cc", "-std=c99", "-O2", source, "-lm", "-o", binary], check=True)
    assert subprocess.check_output([binary], text=True, timeout=10) == EXPECTED
