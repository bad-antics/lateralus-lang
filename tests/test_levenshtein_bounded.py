"""
tests/test_levenshtein_bounded.py — Regression test for stdlib/levenshtein.ltl

Fixes #1709: bounded(a, b, k) must return k + 1 (not the uncapped distance)
when the true distance exceeds k, even in the case where every column
minimum stayed within the bound but the final cell was just over it.
"""
import pytest

from lateralus_lang.compiler import Compiler, Target


@pytest.fixture(scope="module")
def levenshtein():
    """Compile stdlib/levenshtein.ltl to Python and expose its functions."""
    from pathlib import Path
    root = Path(__file__).parent.parent
    c = Compiler()
    r = c.compile_file(str(root / "stdlib" / "levenshtein.ltl"), target=Target.PYTHON)
    assert r.ok, f"levenshtein.ltl failed to compile: {[e.message for e in r.errors[:5]]}"
    ns = {"char_at": lambda s, i: s[i]}
    exec(compile(r.python_src, "levenshtein.ltl", "exec"), ns)
    return ns


def test_bounded_caps_at_k_plus_one(levenshtein):
    # distance("acd", "ba") is 3. With k=1 the result must be capped at k+1=2,
    # and both argument orders must agree (the bug was asymmetric: one order
    # returned 3, the other 2).
    assert levenshtein["distance"]("acd", "ba") == 3
    assert levenshtein["bounded"]("acd", "ba", 1) == 2
    assert levenshtein["bounded"]("ba", "acd", 1) == 2


def test_bounded_within_bound_unchanged(levenshtein):
    # Distances at or below the bound are returned exactly.
    assert levenshtein["bounded"]("abc", "abd", 1) == 1
    assert levenshtein["bounded"]("kitten", "sitting", 5) == 3
    # Exceeding the bound returns k + 1.
    assert levenshtein["bounded"]("kitten", "sitting", 2) == 3
