import subprocess
import sys
from pathlib import Path

# ini.ltl calls split/trim/starts_with/... by bare name, while the Python
# backend preamble only provides str_* variants. These thin wrappers bridge
# that pre-existing gap so the module can run under `lateralus run` here;
# they are test scaffolding, not part of the fix.
SHIMS = """
fn split(s: str, sep: str) { return str_split(s, sep) }
fn trim(s: str) { return str_trim(s) }
fn starts_with(s: str, p: str) { return str_starts_with(s, p) }
fn ends_with(s: str, p: str) { return str_ends_with(s, p) }
fn substr(s: str, start: int, n: int) { return slice(s, start, start + n) }
fn index_of(s: str, p: str) {
    let i = 0
    while i + len(p) <= len(s) {
        if slice(s, i, i + len(p)) == p { return i }
        i = i + 1
    }
    return -1
}
"""

MAIN = """
fn main() {
    let cfg = parse("[test]\\na = true\\nb = \\"true\\"\\nc = \\"null\\"\\nf = yes\\ng = \\"yes\\"\\nh = \\"no\\"")
    println(get(cfg, "test", "a", "missing") == true)
    println(get(cfg, "test", "b", "missing") == "true")
    println(get(cfg, "test", "b", "missing") == true)
    println(get(cfg, "test", "c", "missing") == "null")
    println(get(cfg, "test", "f", "missing") == true)
    println(get(cfg, "test", "g", "missing") == "yes")
    println(get(cfg, "test", "h", "missing") == "no")
}
"""


def test_ini_quoted_values_stay_strings(tmp_path):
    root = Path(__file__).resolve().parents[1]
    module = (root / "stdlib" / "ini.ltl").read_text(encoding="utf-8")
    source = tmp_path / "ini_quoted.ltl"
    source.write_text(SHIMS + module + MAIN, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(source)],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    # unquoted true/yes coerce to bool; quoted "true"/"null"/"yes"/"no"
    # stay strings (b == true must be False).
    assert result.stdout.strip().splitlines() == [
        "True",
        "True",
        "False",
        "True",
        "True",
        "True",
        "True",
    ]
