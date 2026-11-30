"""
tests/test_otsu.py - Tests for Otsu threshold selection port (Python & Lateralus)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest
from examples.rosetta.otsu_threshold import otsu_threshold as py_otsu
from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).parent.parent


def test_python_otsu_empty():
    assert py_otsu([0] * 256) == 0
    assert py_otsu([]) == 0


def test_python_otsu_single_valued():
    hist = [0] * 256
    hist[100] = 500
    # Single valued histogram should yield 0 or boundary threshold
    threshold = py_otsu(hist)
    assert 0 <= threshold < 256


def test_python_otsu_two_peaked():
    hist = [0] * 256
    # Two peaks around bin 50 and bin 200
    for i in range(40, 60):
        hist[i] = 10
    for i in range(190, 210):
        hist[i] = 10
    threshold = py_otsu(hist)
    # Optimal threshold should fall between the two peaks
    assert 50 <= threshold <= 200


def test_lateralus_otsu_compiles():
    path = ROOT / "examples" / "rosetta" / "otsu_threshold.ltl"
    assert path.exists(), "examples/rosetta/otsu_threshold.ltl not found"
    src = path.read_text()
    r = Compiler().compile_source(src, target=Target.PYTHON, filename="otsu_threshold.ltl")
    assert r.ok, f"otsu_threshold.ltl failed to compile: {[e.message for e in r.errors]}"