"""Run from this directory with the path to the compiled Lateralus binary."""

import subprocess
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

from reference import PANEL, REPEAT, ROLLS, cut_roll, inventory


def verify_rolls():
    assert cut_roll(136, 0) == (0, 0, 136)
    assert cut_roll(137, 0) == (1, 0, 0)
    assert cut_roll(137, 31) == (0, 0, 137)
    assert cut_roll(138, 31) == (1, 1, 0)
    assert cut_roll(297, 0) == (2, 23, 0)

    # Independent check: aligned starts are separated by a 160 cm stride.
    stride = ((PANEL + REPEAT - 1) // REPEAT) * REPEAT
    for length, phase in inventory(ROLLS):
        first = (-phase) % REPEAT
        count = 1 + (length - first - PANEL) // stride
        trim = first + (count - 1) * (stride - PANEL)
        assert cut_roll(length, phase) == (count, trim, length - count * PANEL - trim)


def measure(command):
    start = perf_counter()
    output = subprocess.check_output(command, text=True)
    elapsed = perf_counter() - start
    assert output.splitlines() == ["986985", "21950655", "7828355"], output
    return elapsed


if __name__ == "__main__":
    verify_rolls()
    commands = [[sys.executable, "reference.py"], [str(Path(sys.argv[1]).resolve())]]
    samples = [[], []]
    for command in commands:
        measure(command)
    for pair in range(10):
        for i in (pair % 2, 1 - pair % 2):
            samples[i].append(measure(commands[i]))
    py, native = map(median, samples)
    print(f"Python {py:.6f}s, Lateralus C {native:.6f}s, speedup {py / native:.2f}x")
