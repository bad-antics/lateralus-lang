"""Tests for stdlib benchmark references + combined-source generation."""
import importlib.util
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmarks" / "reference"))
import stdlib_bench as ref  # noqa: E402


def test_xxhash_known_vector():
    # XXH64("") seed 0, canonical value
    assert ref.xxhash64(b"", 0) == 0xEF46DB3751D8E999


def test_lz4_roundtrip():
    data = ref.make_bytes(100000, 33333)
    assert ref.lz4_decompress(ref.lz4_compress(data)) == data


def test_chacha20_rfc8439_block():
    # RFC 8439 A.1 vector #1 keystream first bytes, counter 0, zero key/nonce
    out = ref.chacha20_xor(bytes(32), bytes(12), 0, bytes(64))
    assert out[:16].hex() == "76b8e0ada0f13d90405d6ae55386bd28"


def test_aho_usheers():
    hits = ref.aho_find_all(["he", "she", "his", "hers"], "ushers")
    assert sorted(hits) == [(0, 4), (1, 4), (3, 6)]


def test_radix_sort_matches_builtin():
    keys = ref.make_keys(100000)
    assert ref.radix_sort_u32(keys) == sorted(keys)


def test_python_node_outputs_match():
    for bench, size in [("xxhash", 8192), ("lz4", 16384),
                        ("chacha20", 4096), ("aho_corasick", 16384),
                        ("radix_sort", 100000)]:
        py = ref.run(bench, size)
        node = subprocess.run(
            ["node", str(ROOT / "benchmarks/reference/stdlib_bench.js"),
             bench, str(size)], capture_output=True, text=True)
        assert node.returncode == 0, node.stderr
        assert node.stdout.strip() == py, bench


def test_combined_source_renames_collisions():
    spec = importlib.util.spec_from_file_location(
        "rb", ROOT / "benchmarks" / "run_benchmarks.py")
    rb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rb)
    src = rb.combined_stdlib_source("xxhash", 8192)
    assert "fn xx_read_u32_le" in src
    assert "fn cc_read_u32_le" in src
    assert "fn char_at" in src and "fn bytes_of" in src
    assert 'let BENCH = "xxhash"' in src and "let SIZE = 8192" in src
