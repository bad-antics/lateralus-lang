import importlib.util
import sys
from pathlib import Path

import pytest

@pytest.mark.stdlib
def test_consistent_hash_lookup(ch):
    """
    Ensure that lookup() and lookup_n() work without raising TypeError
    when the midpoint calculation yields a non‑integer in the generated
    Python code.
    """
    stdlib_dir = Path(__file__).parents[1] / "stdlib"

    # Compile the required stdlib modules
    hash_res = ch.compile_file(str(stdlib_dir / "hash.ltl"))
    ch_res   = ch.compile_file(str(stdlib_dir / "consistent_hash.ltl"))

    # Prepare a fresh namespace for the generated Python code
    ns = {}

    # Execute the compiled sources
    exec(hash_res.python_src, ns)
    exec(ch_res.python_src,   ns)

    # Wire up the expected runtime helpers (mirroring the minimal reproducer)
    ns["char_code"] = ord
    ns["xor"] = lambda a, b: a ^ b
    ns["hash_fnv1a_64"] = ns["fnv1a_64"]

    # Build a ring and add a few nodes
    ring = ns["new_ring"](4)
    ns["add_node"](ring, "node-a")
    ns["add_node"](ring, "node-b")
    ns["add_node"](ring, "node-c")

    # The calls should succeed without raising TypeError
    ns["lookup"](ring, "user:1001")
    # Also exercise lookup_n (returns list of N nodes)
    ns["lookup_n"](ring, "user:1001", 2)