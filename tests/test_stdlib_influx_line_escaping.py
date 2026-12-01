"""Regression tests for stdlib/influx_line.ltl escaping and quoted values."""
from pathlib import Path

from lateralus_lang.compiler import Compiler, Target

ROOT = Path(__file__).resolve().parent.parent
INFLUX_SOURCE = (ROOT / "stdlib" / "influx_line.ltl").read_text()

RUNTIME_SHIMS = r'''
fn char_at(s: str, i: int) -> str { return slice(s, i, i + 1) }

fn index_of(haystack: str, needle: str) -> int {
    let i = 0
    while i < len(haystack) {
        if slice(haystack, i, i + len(needle)) == needle { return i }
        i = i + 1
    }
    return -1
}

fn try_int(s: str, fallback: int) -> int { return fallback }
'''

CHECKS = r'''
fn main() {
    let bs = "\\"
    let q = "\""

    assert_eq(escape_ident("foo" + bs), "foo" + bs + bs, "ident backslash")
    assert_eq(escape_measurement("cpu" + bs), "cpu" + bs + bs, "measurement backslash")

    let quoted = "m f=" + q + "hello " + bs + q + "world" + bs + q + q
    let parsed = parse_line(quoted)
    assert_true(parsed != nil, "quoted parsed")
    assert_eq(parsed["fields"][0][1], q + "hello " + q + "world" + q + q, "quoted unescape")

    let unterminated = parse_line("m f=" + q + "unterminated")
    assert_true(unterminated == nil, "unterminated rejected")
    println("influx checks ok")
}
'''


def test_influx_escaping_and_quoted_values(monkeypatch):
    monkeypatch.setenv("PYTHONPATH", str(ROOT))
    source = RUNTIME_SHIMS + "\n" + INFLUX_SOURCE + "\n" + CHECKS
    result = Compiler().run_source(
        source, filename="influx_line_test.ltl", target=Target.PYTHON
    )
    assert result.ok, [error.message for error in result.errors]
    assert result.exit_code == 0
