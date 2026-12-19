"""
tests/test_stdlib_csv.py — stdlib csv round-trip regression (#2301)
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def _csv_ns():
    from lateralus_lang.compiler import Compiler, Target
    ns = {"__name__": "csvtest"}
    for module in ("strings", "csv"):
        source = (Path(__file__).parent.parent / "stdlib" / (module + ".ltl")).read_text()
        result = Compiler().compile_source(source, filename=module, target=Target.PYTHON)
        assert result.ok, result.errors
        exec(result.python_src, ns)
    return ns


class TestCsvRoundTrip:
    def test_single_empty_field_row_survives(self):
        csv = _csv_ns()
        rows = [["id"], ["A"], [""], ["B"]]
        wire = csv["generate"](rows, ",")
        assert csv["parse"](wire, ",") == rows
        assert csv["parse"]('id\nA\n""\nB\n', ",") == rows

    def test_plain_rows_round_trip(self):
        csv = _csv_ns()
        rows = [["name", "age"], ["Alice", "30"], ["Bob", "25"]]
        wire = csv["generate"](rows, ",")
        assert csv["parse"](wire, ",") == rows

    def test_empty_field_between_values(self):
        csv = _csv_ns()
        rows = [["a", "", "c"]]
        wire = csv["generate"](rows, ",")
        assert csv["parse"](wire, ",") == rows
