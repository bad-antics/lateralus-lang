"""
tests/test_xxhash.py — Verify xxhash stdlib implementation against canonical vectors.
"""

import pytest

def test_xxhash64_empty(ch):
    """
    Verify that the xxHash64 implementation returns the canonical value for an empty input.
    Expected: 0xEF46DB3751D8E999
    """
    src = """
let empty_hash = hash64([])
"""
    # Compile the LTL source to Python
    py_src = ch.to_python(src)
    # Execute the generated Python code in an isolated namespace
    ns = {}
    exec(py_src, ns)
    # The result should be the 64‑bit integer value defined by the xxHash spec
    assert ns["empty_hash"] == 0xEF46DB3751D8E999