import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

def test_bloom_add_and_contains(ch):
    # Compile the Bloom filter stdlib module
    bloom_path = str(pathlib.Path(__file__).parent.parent / "stdlib" / "bloom.ltl")
    bloom_res = ch.compile_file(bloom_path, target=ch.Target.PYTHON)
    assert bloom_res.ok, f"Bloom compile failed: {bloom_res.errors}"

    # Compile the hash stdlib module (required by bloom)
    hash_path = str(pathlib.Path(__file__).parent.parent / "stdlib" / "hash.ltl")
    hash_res = ch.compile_file(hash_path, target=ch.Target.PYTHON)
    assert hash_res.ok, f"Hash compile failed: {hash_res.errors}"

    # Load both modules into a shared namespace
    ns = {}
    exec(hash_res.python_src, ns)
    exec(bloom_res.python_src, ns)

    # Grab the exported functions
    new_filter = ns["new_filter"]
    add = ns["add"]
    contains_key = ns["contains_key"]

    # Create a filter and test basic operations
    flt = new_filter(128, 3)
    add(flt, "hello")
    assert contains_key(flt, "hello")
    # A different key should not be present
    assert not contains_key(flt, "world")