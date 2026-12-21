import pytest
from lateralus_lang.query_engine import lql

@pytest.mark.parametrize("direction,expected", [("ASC", [3, 1]), ("DESC", [1, 3])])
def test_lql_ordering_puts_unpriced_rows_last(direction, expected):
    rows = [{"id": 1, "price": 7}, {"id": 2, "price": None},
            {"id": 3, "price": 0}, {"id": 4}]
    result = lql(f"SELECT id FROM offers ORDER BY price {direction}", {"offers": rows})
    assert [row["id"] for row in result] == expected + [2, 4]
