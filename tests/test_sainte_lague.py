"""Check the seat table against exact quotient rankings and the native port."""

import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples" / "ports" / "sainte_lague" / "sainte_lague"


@pytest.fixture(scope="module")
def reference() -> bytes:
    return subprocess.check_output([sys.executable, SOURCE.with_suffix(".py")])


def test_quotient_order(reference: bytes) -> None:
    counts = iter(map(int, reference.splitlines()))
    for seats in (7, 120):
        for a in range(101):
            for b in range(101 - a):
                votes = (a, b, 100 - a - b)
                won = (next(counts), next(counts), next(counts))
                assert min(won) >= 0 and sum(won) == seats

                # Even the weakest winning quotient must outrank the best
                # unused one. A lower party index wins an exact tie.
                last = min((Fraction(votes[i], 2 * n - 1), -i) for i, n in enumerate(won) if n)
                unused = max((Fraction(votes[i], 2 * n + 1), -i) for i, n in enumerate(won))
                assert last > unused, (votes, seats, won)
    assert next(counts, None) is None


@pytest.mark.skipif(not shutil.which("gcc"), reason="native port requires GCC")
def test_native_table(reference: bytes, tmp_path: Path) -> None:
    source = tmp_path / "table.c"
    binary = tmp_path / "table.exe"
    subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "c", SOURCE.with_suffix(".ltl"), "-o", source],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(["gcc", "-std=c99", "-O3", source, "-lm", "-o", binary], check=True)
    assert subprocess.check_output([binary]) == reference
