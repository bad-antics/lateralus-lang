"""Tests for the runtime fix that makes stdlib imports actually work.

Before this fix, `import logfmt` in a .ltl program either became a
Python `import logfmt` (ModuleNotFoundError) or was silently dropped
with a "resolved via preamble shims" comment, so no stdlib/*.ltl
module could be used from a program at all — including the repo's own
examples/spiral_search.ltl, which died with NameError.
"""
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from lateralus_lang.compiler import Compiler, Target


def run_source(src, args=None):
    return Compiler().run_source(src, filename="<test>", args=args or [])


def test_bare_import_binds_module_object():
    result = run_source(
        'import logfmt\n'
        'fn main() {\n'
        '    let pairs = logfmt.parse("level=error service=api")\n'
        '    println(str(len(pairs)))\n'
        '}\n')
    assert result.ok, [str(e) for e in result.errors]
    assert result.exit_code == 0


def test_dotted_import_and_from_import():
    result = run_source(
        'import stdlib.logfmt\n'
        'from stdlib.regex import is_email, is_ipv4\n'
        'fn main() {\n'
        '    let pairs = logfmt.parse("a=1 b=two")\n'
        '    println(str(len(pairs)))\n'
        '    println(str(is_email("a@b.com")))\n'
        '    println(str(is_ipv4("10.0.0.1")))\n'
        '}\n')
    assert result.ok, [str(e) for e in result.errors]
    assert result.exit_code == 0


def test_regex_module_parses_and_matches():
    # stdlib/regex.ltl used to fail parsing outright (`fn match` is a
    # keyword) and its {n,m} quantifiers were read as interpolation.
    result = Compiler().compile_file(
        str(PROJECT_ROOT / "stdlib" / "regex.ltl"), target=Target.CHECK)
    assert result.ok, [str(e) for e in result.errors]
    result = run_source(
        'import regex\n'
        'fn main() {\n'
        '    println(str(regex.is_email("a@b.com")))\n'
        '    println(str(regex.is_ipv4("10.0.0.1")))\n'
        '    println(str(regex.is_email("not-an-email")))\n'
        '}\n')
    assert result.ok and result.exit_code == 0


def test_double_brace_literal():
    # `{{` in a string literal is one literal `{` (the old lexer
    # compared one character with the two-character string "{{").
    result = run_source(
        'fn main() {\n'
        '    println("a{{2,}b")\n'
        '}\n')
    assert result.ok and result.exit_code == 0


def test_args_reach_the_program():
    result = run_source(
        'fn main() {\n'
        '    let a = args()\n'
        '    println(str(len(a)))\n'
        '    println(a[0])\n'
        '}\n', args=["--filter", "level=error"])
    assert result.ok, [str(e) for e in result.errors]
    assert result.exit_code == 0


def test_stdin_read_line_eof():
    # stdin_read_line() returns nil at EOF instead of raising.
    result = run_source(
        'fn main() {\n'
        '    let line = stdin_read_line()\n'
        '    if line == nil { println("eof") }\n'
        '}\n')
    assert result.ok and result.exit_code == 0
