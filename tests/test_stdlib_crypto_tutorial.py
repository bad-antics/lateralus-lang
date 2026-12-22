"""
tests/test_stdlib_crypto_tutorial.py — pinned end-to-end coverage for the
stdlib/crypto.ltl tutorial (docs/blog/stdlib-crypto-tutorial.md).

Verifies that examples/crypto_tutorial.ltl and
tests/stdlib_crypto_tutorial.ltl type-check and that running the example
through the real compile-to-Python pipeline produces the exact pinned
hash/HMAC/PBKDF2/base64/hex vectors documented in the tutorial.
"""
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.compiler import Compiler, Target

REPO_ROOT = pathlib.Path(__file__).parent.parent
EXAMPLE = REPO_ROOT / "examples" / "crypto_tutorial.ltl"
TEST_VECTORS_LTL = REPO_ROOT / "tests" / "stdlib_crypto_tutorial.ltl"


def test_example_type_checks():
    result = Compiler().compile_file(str(EXAMPLE), target=Target.CHECK)
    assert result.ok, [e.message for e in result.errors]


def test_vectors_ltl_type_checks():
    result = Compiler().compile_file(str(TEST_VECTORS_LTL), target=Target.CHECK)
    assert result.ok, [e.message for e in result.errors]


def _run_example_and_capture_stdout() -> str:
    result = Compiler().compile_file(str(EXAMPLE), target=Target.PYTHON)
    assert result.ok, [e.message for e in result.errors]
    proc = subprocess.run(
        [sys.executable, "-c", result.python_src],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def test_example_runs_and_prints_pinned_vectors():
    stdout = _run_example_and_capture_stdout()
    expected_lines = [
        "sha256('abc')    = ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        "sha512('abc')    = ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39"
        "a2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f",
        "blake2b('abc')   = bddd813c634239723171ef3fee98579b94964e3bb1cb3e427262c8c068d52319",
        "sha3_256('abc')  = 3a985da74fe225b2045c172d6bd390bd855f086e3e9d525b46bfe24511431532",
        "md5('abc')       = 900150983cd24fb0d6963f7d28e17f72",
        "hmac_sha256(key, msg) = f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8",
        "hash_password(...) = f4dd6b2e6567d2765193363315124341b9decfee6000f5ceb610f0dede1fb1e6",
        "to_base64('hello world') = aGVsbG8gd29ybGQ=",
        "to_hex('abc') = 616263",
        "All stdlib/crypto.ltl vectors verified.",
    ]
    for line in expected_lines:
        assert line in stdout


def test_pinned_vectors_match_hashlib_directly():
    """The tutorial's pinned values are not just self-consistent with the
    example — they match Python's own hashlib/hmac/base64, the same
    primitives stdlib/crypto.ltl's preamble shims delegate to."""
    import base64
    import hashlib
    import hmac as hmac_mod

    assert hashlib.sha256(b"abc").hexdigest() == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    assert hmac_mod.new(b"key", b"The quick brown fox jumps over the lazy dog",
                         hashlib.sha256).hexdigest() == (
        "f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8"
    )
    assert hashlib.pbkdf2_hmac(
        "sha256", b"correct-horse-battery-staple", b"somesalt", 100000, dklen=32
    ).hex() == "f4dd6b2e6567d2765193363315124341b9decfee6000f5ceb610f0dede1fb1e6"
    assert base64.b64encode(b"hello world").decode() == "aGVsbG8gd29ybGQ="
