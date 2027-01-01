"""
tests/test_stdlib_semver_tutorial.py
===========================================================================
Deterministic pinned tests for stdlib/semver tutorial.
Tests cover: parsing, stable > pre-release, pre-release ordering,
build metadata ignored, comparisons, and bumps.
"""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import pytest
from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).parent.parent

def run_ltl(src):
    import contextlib, io
    r = Compiler().compile_source(src, target=Target.PYTHON, filename="<test>")
    assert r.ok, f"Compile failed: {r.errors}"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(r.python_src, {"__builtins__": __builtins__})
    return buf.getvalue()

HELPERS = """
fn parse(version: str) -> list {
    let s = version
    if len(s) > 0 && (s[0] == "v" || s[0] == "V") {
        s = slice(s, 1, len(s))
    }
    let build = ""
    let plus_idx = s.find("+")
    if plus_idx >= 0 {
        build = slice(s, plus_idx + 1, len(s))
        s = slice(s, 0, plus_idx)
    }
    let pre = ""
    let dash_idx = s.find("-")
    if dash_idx >= 0 {
        pre = slice(s, dash_idx + 1, len(s))
        s = slice(s, 0, dash_idx)
    }
    let parts = s.split(".")
    let major = int(parts[0])
    let minor = 0
    let patch = 0
    if len(parts) > 1 {
        minor = int(parts[1])
    }
    if len(parts) > 2 {
        patch = int(parts[2])
    }
    return [major, minor, patch, pre, build]
}

fn compare(a: list, b: list) -> int {
    if a[0] < b[0] { return -1 }
    if a[0] > b[0] { return 1 }
    if a[1] < b[1] { return -1 }
    if a[1] > b[1] { return 1 }
    if a[2] < b[2] { return -1 }
    if a[2] > b[2] { return 1 }
    let a_pre = a[3]
    let b_pre = b[3]
    if len(a_pre) == 0 && len(b_pre) == 0 {
        return 0
    }
    if len(a_pre) == 0 {
        return 1
    }
    if len(b_pre) == 0 {
        return -1
    }
    if a_pre < b_pre {
        return -1
    }
    if a_pre > b_pre {
        return 1
    }
    return 0
}

fn format(major: int, minor: int, patch: int) -> str {
    return str(major) + "." + str(minor) + "." + str(patch)
}

fn format_full(major: int, minor: int, patch: int, pre: str, build: str) -> str {
    let s = format(major, minor, patch)
    if len(pre) > 0 {
        s = s + "-" + pre
    }
    if len(build) > 0 {
        s = s + "+" + build
    }
    return s
}

fn to_string(v: list) -> str {
    return format_full(v[0], v[1], v[2], v[3], v[4])
}

fn bump_major(v: list) -> list {
    return [v[0] + 1, 0, 0, "", ""]
}

fn bump_minor(v: list) -> list {
    return [v[0], v[1] + 1, 0, "", ""]
}

fn bump_patch(v: list) -> list {
    return [v[0], v[1], v[2] + 1, "", ""]
}
"""

def run(body):
    return run_ltl(HELPERS + f"\nfn main() {{\n{body}\n}}\n")

# === Parsing ===
def test_parse_simple():
    out = run('let v = parse("1.2.3")\nprintln(v[0])\nprintln(v[1])\nprintln(v[2])')
    assert out.strip().split("\n") == ["1", "2", "3"]

def test_parse_prerelease():
    out = run('let v = parse("2.0.0-beta.1")\nprintln(v[3])')
    assert out.strip() == "beta.1"

def test_parse_build():
    out = run('let v = parse("1.0.0+build.42")\nprintln(v[4])')
    assert out.strip() == "build.42"

def test_parse_full():
    out = run('let v = parse("1.0.0-alpha+build.42")\nprintln(v[3])\nprintln(v[4])')
    assert out.strip().split("\n") == ["alpha", "build.42"]

def test_parse_v_prefix():
    out = run('let v = parse("v3.2.1")\nprintln(v[0])')
    assert out.strip() == "3"

def test_parse_uppercase_v():
    out = run('let v = parse("V1.0.0")\nprintln(v[0])')
    assert out.strip() == "1"

# === Stable > Pre-release ===
def test_stable_gt_prerelease():
    out = run('println(compare(parse("1.0.0"), parse("1.0.0-alpha")))')
    assert out.strip() == "1"

def test_prerelease_lt_stable():
    out = run('println(compare(parse("1.0.0-beta"), parse("1.0.0")))')
    assert out.strip() == "-1"

def test_both_stable_equal():
    out = run('println(compare(parse("1.0.0"), parse("1.0.0")))')
    assert out.strip() == "0"

# === Pre-release ordering ===
def test_alpha_lt_beta():
    out = run('println(compare(parse("1.0.0-alpha"), parse("1.0.0-beta")))')
    assert out.strip() == "-1"

def test_beta_gt_alpha():
    out = run('println(compare(parse("1.0.0-beta"), parse("1.0.0-alpha")))')
    assert out.strip() == "1"

def test_same_prerelease_equal():
    out = run('println(compare(parse("1.0.0-rc.1"), parse("1.0.0-rc.1")))')
    assert out.strip() == "0"

# === Build metadata ignored ===
def test_build_metadata_ignored():
    out = run('println(compare(parse("1.0.0+build.1"), parse("1.0.0+build.2")))')
    assert out.strip() == "0"

def test_build_vs_no_build():
    out = run('println(compare(parse("1.0.0+build.1"), parse("1.0.0")))')
    assert out.strip() == "0"

def test_prerelease_different_build():
    out = run('println(compare(parse("1.0.0-alpha+b1"), parse("1.0.0-alpha+b99")))')
    assert out.strip() == "0"

# === Comparisons (SemVer != string) ===
def test_major_numeric_not_lexicographic():
    out = run('println(compare(parse("10.0.0"), parse("2.0.0")))')
    assert out.strip() == "1"  # 10 > 2 (string would say "10" < "2")

def test_minor_comparison():
    out = run('println(compare(parse("1.2.3"), parse("1.3.0")))')
    assert out.strip() == "-1"

def test_patch_comparison():
    out = run('println(compare(parse("1.2.3"), parse("1.2.4")))')
    assert out.strip() == "-1"

def test_equal_versions():
    out = run('println(compare(parse("1.2.3"), parse("1.2.3")))')
    assert out.strip() == "0"

def test_higher_major_wins():
    out = run('println(compare(parse("2.0.0"), parse("1.99.99")))')
    assert out.strip() == "1"

# === Bumping ===
def test_bump_major():
    out = run('println(to_string(bump_major(parse("1.2.3"))))')
    assert out.strip() == "2.0.0"

def test_bump_minor():
    out = run('println(to_string(bump_minor(parse("1.2.3"))))')
    assert out.strip() == "1.3.0"

def test_bump_patch():
    out = run('println(to_string(bump_patch(parse("1.2.3"))))')
    assert out.strip() == "1.2.4"

def test_bump_clears_prerelease():
    out = run('println(to_string(bump_patch(parse("1.2.3-alpha+build.42"))))')
    assert out.strip() == "1.2.4"

# === Formatting ===
def test_format_simple():
    out = run('println(format(1, 2, 3))')
    assert out.strip() == "1.2.3"

def test_format_full_prerelease():
    out = run('println(format_full(1, 2, 3, "alpha", ""))')
    assert out.strip() == "1.2.3-alpha"

def test_format_full_build():
    out = run('println(format_full(1, 2, 3, "", "build.42"))')
    assert out.strip() == "1.2.3+build.42"

def test_format_full_complete():
    out = run('println(format_full(1, 2, 3, "alpha", "build.42"))')
    assert out.strip() == "1.2.3-alpha+build.42"

def test_to_string_roundtrip():
    out = run('println(to_string(parse("2.0.0-beta.1")))')
    assert out.strip() == "2.0.0-beta.1"

# === Files exist ===
def test_tutorial_file_exists():
    assert (ROOT / "docs" / "stdlib-semver-tutorial.ltlml").exists()

def test_example_file_exists():
    assert (ROOT / "examples" / "semver_demo.ltl").exists()

def test_stdlib_semver_exists():
    assert (ROOT / "stdlib" / "semver.ltl").exists()
