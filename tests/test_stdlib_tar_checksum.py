"""Regression tests for stdlib/tar.ltl checksum, bounds and ustar prefix handling."""
from pathlib import Path

from lateralus_lang.compiler import Compiler, Target

ROOT = Path(__file__).resolve().parent.parent
TAR_SOURCE = (ROOT / "stdlib" / "tar.ltl").read_text()

RUNTIME_SHIMS = r'''
fn char_at(s: str, i: int) -> str { return slice(s, i, i + 1) }

fn bytes_of(s: str) -> list {
    let out = []
    let i = 0
    while i < len(s) {
        out = out + [ord(char_at(s, i))]
        i = i + 1
    }
    return out
}

fn parse_int_base(s: str, base: int) -> int {
    let value = 0
    let i = 0
    while i < len(s) {
        let digit = ord(char_at(s, i)) - 48
        if digit > 9 { digit = digit - 7 }
        value = value * base + digit
        i = i + 1
    }
    return value
}

fn itoa_base(v: int, base: int) -> str {
    if v == 0 { return "0" }
    let digits = "0123456789ABCDEF"
    let out = ""
    let n = v
    while n > 0 {
        out = char_at(digits, n % base) + out
        n = idiv(n, base)
    }
    return out
}

fn panic(message: str) { throw ParseError(message) }
'''

CHECKS = r'''
fn main() {
    let entry = {}
    entry["name"] = "hello.txt"
    entry["bytes"] = [72, 105, 33, 10]
    let archive = write([entry])

    let entries = read(archive)
    assert_eq(len(entries), 1, "one entry")
    assert_eq(entries[0]["name"], "hello.txt", "name")
    assert_eq(entries[0]["bytes"], [72, 105, 33, 10], "bytes")

    let bad_checksum = archive
    bad_checksum[148] = 0
    let checksum_rejected = false
    try { read(bad_checksum) } recover ParseError(e) { checksum_rejected = true }
    assert_true(checksum_rejected, "corrupt checksum accepted")

    let truncated = slice(archive, 0, 514)
    let truncation_rejected = false
    try { read(truncated) } recover ParseError(e) { truncation_rejected = true }
    assert_true(truncation_rejected, "truncated entry accepted")

    let long_name = ""
    let i = 0
    while i < 8 {
        long_name = long_name + "segment0123456789/"
        i = i + 1
    }
    long_name = long_name + "file.txt"
    let long_entry = {}
    long_entry["name"] = long_name
    long_entry["bytes"] = [65]
    let long_entries = read(write([long_entry]))
    assert_eq(len(long_entries), 1, "one long entry")
    assert_eq(long_entries[0]["name"], long_name, "ustar prefix roundtrip")
    assert_eq(long_entries[0]["bytes"], [65], "long entry bytes")

    println("tar checks ok")
}
'''


def test_tar_checksum_bounds_and_prefix(monkeypatch):
    monkeypatch.setenv("PYTHONPATH", str(ROOT))
    source = RUNTIME_SHIMS + "\n" + TAR_SOURCE + "\n" + CHECKS
    result = Compiler().run_source(
        source, filename="tar_checksum_test.ltl", target=Target.PYTHON
    )
    assert result.ok, [error.message for error in result.errors]
    assert result.exit_code == 0
