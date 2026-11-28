from pathlib import Path

import pytest

from lateralus_lang.compiler import Compiler, Target

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def scim():
    source = (ROOT / "stdlib" / "scim.ltl").read_text()
    result = Compiler().compile_source(source, target=Target.PYTHON, filename="stdlib/scim.ltl")
    assert result.ok, [e.message for e in result.errors]
    namespace = {
        "char_at": lambda s, i: s[i],
        "slice": lambda s, start, end: s[start:end],
        "split": lambda s, sep: s.split(sep),
    }
    exec(result.python_src, namespace)
    return namespace


def test_lex_filter_escaped_quotes(scim):
    expr = 'displayName eq "Alice \\"Bob\\""'
    assert scim["lex_filter"](expr) == [
        "displayName",
        "eq",
        '"Alice \\"Bob\\""',
    ]
    assert scim["lex_filter"]('userName eq "alice') == []


def test_malformed_filters_return_nil(scim):
    assert scim["parse_filter"]("") is None
    assert scim["parse_filter"]("userName eq") is None
    assert scim["parse_filter"]("(") is None


def test_get_path_non_map_returns_empty(scim):
    assert scim["get_path"]({"userName": "alice"}, "userName.sub") == ""
    assert scim["get_path"]({"userName": {"sub": "x"}}, "userName.sub") == "x"
