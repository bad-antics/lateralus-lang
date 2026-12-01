"""
tests/test_dict_encoding.py — Unit tests for stdlib/dict_encoding.ltl
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest
from lateralus_lang.compiler import Compiler, Target


@pytest.fixture
def compiled_dict_encoding():
    lib_path = pathlib.Path(__file__).parent.parent / "stdlib" / "dict_encoding.ltl"
    source = lib_path.read_text(encoding="utf-8")
    
    # Test runner wrapper to execute via Python backend
    test_src = source + """
fn test_roundtrip() -> bool {
    let raw = ["apple", "banana", "apple", "cherry", "banana"]
    let enc = encode(raw)
    let dec = decode(enc)
    if len(dec) != len(raw) { return false }
    let i = 0
    while i < len(raw) {
        if dec[i] != raw[i] { return false }
        i = i + 1
    }
    return true
}

fn test_cardinality_and_bits() -> bool {
    let raw = ["a", "b", "c", "d"]
    let enc = encode(raw)
    if cardinality(enc) != 4 { return false }
    if index_bit_width(enc) != 2 { return false }
    return true
}
"""
    r = Compiler().compile_source(test_src, target=Target.PYTHON, filename="test_dict_encoding_runner.ltl")
    assert r.ok, f"Compilation failed: {[e.message for e in r.errors]}"
    
    ns = {}
    exec(r.python_src, ns)
    return ns


def test_dict_encoding_python_roundtrip(compiled_dict_encoding):
    assert compiled_dict_encoding["test_roundtrip"]() is True


def test_dict_encoding_cardinality(compiled_dict_encoding):
    assert compiled_dict_encoding["test_cardinality_and_bits"]() is True


def test_sixty_five_round_trips():
    lib_path = pathlib.Path(__file__).parent.parent / "stdlib" / "dict_encoding.ltl"
    source = lib_path.read_text(encoding="utf-8")
    
    test_src = source + """
fn test_many() -> bool {
    let items = []
    let i = 0
    while i < 65 {
        if i % 3 == 0 { items = items + ["status_active"] }
        else if i % 3 == 1 { items = items + ["status_pending"] }
        else { items = items + ["status_closed"] }
        i = i + 1
    }
    let enc = encode(items)
    let dec = decode(enc)
    return len(dec) == 65 and cardinality(enc) == 3 and index_bit_width(enc) >= 1
}
"""
    r = Compiler().compile_source(test_src, target=Target.PYTHON, filename="test_65.ltl")
    assert r.ok
    ns = {}
    exec(r.python_src, ns)
    assert ns["test_many"]() is True