"""Regression tests for stdlib/csv.ltl delimiter handling (issue #2428)."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).parent.parent
CSV_PATH = ROOT / "stdlib" / "csv.ltl"

# csv.ltl calls helpers provided by stdlib/strings.ltl (split, trim, replace);
# the Python-target preamble only exposes their str_* equivalents.
_HELPERS = """
fn split(s: str, sep: str) -> list { return str_split(s, sep) }
fn trim(s: str) -> str { return str_trim(s) }
fn replace(s: str, a: str, b: str) -> str { return str_replace(s, a, b) }
fn has_key(m: map, k: str) -> bool { return map_has(m, k) }
"""


@pytest.fixture(scope="module")
def csv_ns():
    src = CSV_PATH.read_text() + "\n" + _HELPERS
    result = Compiler().compile_source(
        src, target=Target.PYTHON, filename="csv_stdlib_test.ltl"
    )
    assert result.ok, [e.message for e in result.errors[:5]]
    ns = {"__name__": "csv_stdlib_test"}
    exec(result.python_src, ns)
    return ns


class TestCsvMulticharDelimiter:
    def test_generate_and_parse_multichar_roundtrip(self, csv_ns):
        generate = csv_ns["generate"]
        parse = csv_ns["parse"]

        wire = generate([["alpha", "beta"]], "||")
        assert wire == "alpha||beta\n"

        rows = parse(wire, "||")
        assert rows == [["alpha", "beta"]]
        assert len(rows[0]) == 2

    def test_quoted_and_empty_fields_multichar_roundtrip(self, csv_ns):
        generate = csv_ns["generate"]
        parse = csv_ns["parse"]

        wire = generate([["a||b", "", "c"]], "||")
        assert wire == '"a||b"||||c\n'

        rows = parse(wire, "||")
        assert rows == [["a||b", "", "c"]]
        assert len(rows[0]) == 3

    def test_multichar_delimiter_inside_quotes_not_split(self, csv_ns):
        parse = csv_ns["parse"]

        assert parse('"a||b"||c', "||") == [["a||b", "c"]]
        assert parse('x||"a||b"', "||") == [["x", "a||b"]]
        assert parse('"a""||b"||c', "||") == [['a"||b', "c"]]

    def test_parse_dict_multichar_header_and_records(self, csv_ns):
        parse_dict = csv_ns["parse_dict"]

        text = "name||age\nAlice||30\nBob||\n"
        records = parse_dict(text, "||")
        assert records == [
            {"name": "Alice", "age": "30"},
            {"name": "Bob", "age": ""},
        ]

    def test_generate_dict_multichar_roundtrip(self, csv_ns):
        generate_dict = csv_ns["generate_dict"]
        parse_dict = csv_ns["parse_dict"]

        records = [
            {"name": "Alice", "age": "30"},
            {"name": "Bob", "age": ""},
        ]
        wire = generate_dict(records, ["name", "age"], "||")
        assert wire == "name||age\nAlice||30\nBob||\n"
        assert parse_dict(wire, "||") == records

    def test_multichar_delimiter_edge_positions(self, csv_ns):
        parse = csv_ns["parse"]

        assert parse("a||", "||") == [["a", ""]]
        assert parse("||a", "||") == [["", "a"]]
        assert parse("||", "||") == [["", ""]]
        assert parse("a||||b", "||") == [["a", "", "b"]]
        assert parse("a||||", "||") == [["a", "", ""]]
        assert parse("a|", "||") == [["a|"]]
        assert parse("a|b", "||") == [["a|b"]]
        assert parse("a|||b", "||") == [["a", "|b"]]

    def test_multichar_multiline_and_quoted_trailing_delimiter(self, csv_ns):
        parse = csv_ns["parse"]

        assert parse('"a||b"||', "||") == [["a||b", ""]]
        assert parse("a||b\nc||\n||d\n", "||") == [["a", "b"], ["c", ""], ["", "d"]]
        assert parse('"a||b"||\n"c"||||', "||") == [["a||b", ""], ["c", "", ""]]


class TestCsvSingleCharDelimiterRegression:
    def test_single_char_delimiter_parse_behavior(self, csv_ns):
        parse = csv_ns["parse"]

        assert parse("a,b,c\n1,2,3\n", ",") == [["a", "b", "c"], ["1", "2", "3"]]
        assert parse('a,"b,c",d', ",") == [["a", "b,c", "d"]]
        assert parse('"a""b",c', ",") == [['a"b', "c"]]
        assert parse("a,,b,", ",") == [["a", "", "b", ""]]
        assert parse("a|b||c|", "|") == [["a", "b", "", "c", ""]]

    def test_single_char_delimiter_generate_roundtrip(self, csv_ns):
        generate = csv_ns["generate"]
        parse = csv_ns["parse"]

        rows = [["a", "b,c", "", 'd"e']]
        wire = generate(rows, ",")
        assert wire == 'a,"b,c",,"d""e"\n'
        assert parse(wire, ",") == rows

    def test_empty_delimiter_defaults_to_comma(self, csv_ns):
        parse = csv_ns["parse"]
        generate = csv_ns["generate"]

        assert parse("a,b\n", "") == [["a", "b"]]
        assert generate([["a", "b"]], "") == "a,b\n"
