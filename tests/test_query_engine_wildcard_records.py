"""
Regression tests for wildcard row aggregates in the LQL query engine.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lateralus_lang.query_engine import Query, lql


def test_wildcard_row_aggregates_keep_records():
    rows = [{"id": 81}, {"id": 94}]
    result = lql(
        "SELECT COLLECT(*) AS batch, FIRST(*) AS head, LAST(*) AS tail, "
        "COUNT(*) AS n FROM orders",
        {"orders": rows},
    )

    assert result == [{"batch": rows, "head": rows[0], "tail": rows[1], "n": 2}]
    assert Query().from_(rows).aggregate("batch", "collect").execute() == [{"batch": rows}]


def test_empty_wildcard_row_aggregates_keep_empty_results():
    result = lql(
        "SELECT COLLECT(*) AS batch, FIRST(*) AS head, LAST(*) AS tail, "
        "COUNT(*) AS n FROM orders",
        {"orders": []},
    )

    assert result == [{"batch": [], "head": None, "tail": None, "n": 0}]
