"""Tests for the stdlib ingest benchmark suite.

Covers:
  · combined-source builder (module namespacing, driver substitution)
  · the pure-Python reference implementations in benchmarks/reference/bench.py
  · one end-to-end run of the combined .ltl source (xxhash64) against the
    Python reference so the two sides cannot drift apart silently
"""
import importlib.util
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

ROOT = pathlib.Path(__file__).parent.parent
BENCH_DIR = ROOT / "benchmarks"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


harness = _load("run_benchmarks", BENCH_DIR / "run_benchmarks.py")
ref = _load("bench_ref", BENCH_DIR / "reference" / "bench.py")


class TestStdlibSuiteBuilder:
    def test_namespacing_avoids_collisions(self):
        src = harness.build_stdlib_source("xxhash64")
        # Public entry points are namespaced as <module>_<fn>
        assert "fn xxhash_hash64(" in src
        assert "fn lz4_compress(" in src
        assert "fn chacha20_xor(" in src
        assert "fn aho_corasick_build(" in src
        assert "fn radix_sort_radix_sort_u32(" in src
        # Both xxhash and chacha20 define a private read_u32_le; both must be
        # prefixed so the combined file does not silently shadow one another.
        assert "fn xxhash_read_u32_le(" in src
        assert "fn chacha20_read_u32_le(" in src
        assert "\nfn read_u32_le(" not in src

    def test_driver_placeholder_is_replaced(self):
        src = harness.build_stdlib_source("chacha20")
        assert 'let BENCH = "chacha20"' in src
        assert "__BENCH__" not in src

    def test_combined_source_compiles(self):
        from lateralus_lang.compiler import Compiler, Target

        src = harness.build_stdlib_source("lz4")
        r = Compiler().compile_source(src, target=Target.PYTHON,
                                      filename="stdlib_suite.ltl")
        assert r.ok, [e.message for e in r.errors][:5]


class TestReferenceImplementations:
    def test_xxhash64_known_vectors(self):
        assert ref.xxhash64([], 0) == 0xEF46DB3751D8E999
        assert ref.xxhash64(list(b"abc"), 0) == 0x44BC2CF5AD770999
        assert ref.xxhash64(list(b"abc"), 1) != ref.xxhash64(list(b"abc"), 0)

    def test_radix_sort_matches_sorted(self):
        xs = [(i * 2654435761) & 0xFFFFFFFF for i in range(5000)]
        assert ref.radix_sort_u32(list(xs)) == sorted(xs)

    def test_aho_corasick_basic(self):
        auto = ref.aho_build(["he", "she", "his", "hers"])
        assert ref.aho_find_all(auto, "ushers") == [(1, 4), (0, 4), (3, 6)]

    def test_lz4_roundtrip(self):
        src = ref.repeat_bytes(ref.base_bytes(), 65536)
        packed = ref.lz4_compress(src)
        assert ref.lz4_decompress(packed) == bytes(src)

    def test_chacha20_xor_is_involutive(self):
        key = ref.repeat_bytes([1, 2, 3, 4, 5, 6, 7, 8], 32)
        nonce = ref.repeat_bytes([9, 10, 11, 12], 12)
        pt = ref.repeat_bytes(ref.base_bytes(), 256)
        ct = ref.chacha20_xor(key, nonce, 1, pt)
        assert ct != bytes(pt)
        assert ref.chacha20_xor(key, nonce, 1, ct) == bytes(pt)


class TestCombinedSourceMatchesReference:
    def test_xxhash64_combined_source_matches_python(self, tmp_path):
        src = harness.build_stdlib_source("xxhash64")
        path = tmp_path / "stdlib_suite.ltl"
        path.write_text(src, encoding="utf-8")
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
        proc = subprocess.run(
            [sys.executable, "-m", "lateralus_lang", "run", str(path)],
            capture_output=True, text=True, env=env, timeout=120,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip() == ref.bench_xxhash64()
