"""Check the replacement policy by simulating actual trades, then test the port."""

import os
import shutil
import subprocess
import sys
from itertools import product
from pathlib import Path

import pytest

from benchmarks.reference.fleet import LIMIT, RESALE, fleet, optimize

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "benchmarks/src/fleet.ltl"


def brute_force(age: int, years: int, price: int, wear: int) -> tuple[int, int]:
    """Simulate every action sequence, trying keep first to break ties."""
    best = None
    for actions in product((0, 1), repeat=years):
        current = age
        total = mask = 0
        for year, trade in enumerate(actions):
            if trade:
                total += price * (100 - RESALE[current])
                mask |= 1 << year
                current = 0
            elif current == LIMIT:
                break
            total += 500 + wear * current**2
            current += 1
        else:
            total -= price * RESALE[current]
            if best is None or total < best[0]:
                best = total, mask
    assert best is not None
    return best


def test_short_horizons() -> None:
    """Every vehicle with at most eight years can be checked exhaustively."""
    for vehicle in fleet():
        if vehicle[1] <= 8:
            assert optimize(*vehicle) == brute_force(*vehicle), vehicle


def test_boundary_decisions() -> None:
    """Check terminal value, a trade threshold, and the age limit."""
    assert optimize(5, 0, 250, 160) == (-10_000, 0)  # Immediate sale
    assert optimize(5, 1, 250, 160) == (-4_000, 0)  # Tie, keep
    assert optimize(5, 1, 250, 161) == (-4_000, 1)  # Trade now
    assert optimize(12, 1, 250, 0) == (3_000, 1)  # Mandatory trade


def test_backend_parity(tmp_path: Path) -> None:
    """Match costs and schedules on both Lateralus backends."""
    python = sys.executable
    reference = subprocess.check_output([python, ROOT / "benchmarks/reference/fleet.py"])
    assert len(reference.splitlines()) == 2 * 16_384
    cli = [python, "-m", "lateralus_lang"]
    # The interpreter launches a temporary Python file outside the source tree.
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    interpreted = subprocess.check_output([*cli, "run", SOURCE], cwd=ROOT, env=env)
    assert interpreted == reference
    if not shutil.which("cc"):
        pytest.skip("A C compiler is needed to check the native port")
    source, binary = tmp_path / "fleet.c", tmp_path / "fleet"
    subprocess.run([*cli, "c", SOURCE, "-o", source], cwd=ROOT, check=True)
    subprocess.run(["cc", "-std=c99", "-O2", source, "-lm", "-o", binary], check=True)
    assert subprocess.check_output([binary]) == reference
