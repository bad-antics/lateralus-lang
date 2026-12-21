import pytest

from lateralus_lang.query_engine import Query


@pytest.mark.parametrize("operation, expected", [("count", 2), ("sum", 12), ("avg", 6)])
def test_callable_aggregates_skip_nulls_and_keep_zero(operation, expected):
    rows = [{"v": 0}, {"v": None}, {"v": 12}]
    calls = []

    def select(row):
        calls.append(row)
        return row["v"]

    result = Query().from_(rows).aggregate("value", operation, select).execute()
    assert result[0]["value"] == expected
    assert calls == rows
