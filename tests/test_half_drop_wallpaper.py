"""Regression tests for the half-drop wallpaper example and its C backend."""

import random
import subprocess
import sys
from pathlib import Path

import pytest

from benchmarks.reference.half_drop_wallpaper import plan
from benchmarks.run_half_drop_wallpaper import COMPILER, OUTPUT, REFERENCE, SOURCE, build_native


def _cases() -> list[tuple[int, int, int, int]]:
    # Invalid input, exact fits, phase resets and a repeat longer than the roll.
    cases = [
        (-1, 80, 10, 4), (2, 0, 5, 10), (3, 10, 0, 10), (1, 50, 10, 0),
        (2, 10, 5, 5), (3, 10, 5, 10), (1, 5, 5, 60), (0, 5, 10, 4),
        (3, 17, 1, 2), (2, 10, 6, 8), (1, 9, 10, 2), (0, 0, 0, 0),
        (4, 7, 4, 6), (8, 6, 1, 2), (2, 9, 4, 8), (1, 10, 1, -2),
    ]
    rng = random.Random(4815)
    for _ in range(112):
        cases.append((
            rng.randrange(45), rng.randrange(1, 200), rng.randrange(1, 90),
            2 * rng.randrange(1, 40),
        ))
    return cases


def _search(count: int, roll: int, height: int, repeat: int) -> tuple[int, int, int]:
    """Check every possible starting millimetre without using the port's skip formula."""
    if count < 0 or min(roll, height, repeat) <= 0 or repeat % 2:
        return -1, -1, -1
    if count == 0:
        return 0, 0, 0
    rolls, cursor, trim = 1, 0, 0
    for index in range(count):
        phase = index % 2 * (repeat // 2)
        for attempt in range(2):
            positions = range(cursor, roll - height + 1)
            start = next((pos for pos in positions if pos % repeat == phase), None)
            if start is not None:
                trim += start - cursor
                cursor = start + height
                break
            if attempt == 0:
                rolls += 1
                cursor = 0
        else:
            return -1, -1, -1
    return rolls, trim, rolls * roll - count * height - trim


@pytest.mark.examples
def test_reference() -> None:
    """Pin all seven triples and independently check the Python calculation."""
    result = subprocess.check_output([sys.executable, "-B", REFERENCE], text=True, timeout=60)
    assert result == OUTPUT
    for case in _cases():
        assert plan(*case) == _search(*case), case


@pytest.mark.examples
@pytest.mark.skipif(not COMPILER, reason="No C compiler on PATH")
def test_native_example(tmp_path: Path) -> None:
    """Compile and execute the unmodified example, including the million-strip case."""
    exe = build_native(SOURCE, tmp_path)
    assert subprocess.check_output([exe], text=True, timeout=60) == OUTPUT


@pytest.mark.examples
@pytest.mark.skipif(not COMPILER, reason="No C compiler on PATH")
def test_native_small_cases(tmp_path: Path) -> None:
    """Use a temporary entry point to check the same 128 cases in one native run."""
    body, marker, _ = SOURCE.read_text(encoding="utf-8").partition("fn main()")
    assert marker, "Expected an example with a main function"
    cases = _cases()
    calls = "".join(f"    plan{case}\n" for case in cases)
    program = tmp_path / "half_drop_cases.ltl"
    program.write_text(body + "fn main() -> void {\n" + calls + "}\n", encoding="utf-8")
    exe = build_native(program, tmp_path)
    output = subprocess.check_output([exe], text=True, timeout=60).splitlines()
    assert len(output) == 3 * len(cases)
    for index, case in enumerate(cases):
        actual = tuple(map(int, output[3 * index : 3 * index + 3]))
        assert actual == _search(*case), case
