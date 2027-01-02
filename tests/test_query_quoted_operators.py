"""Comparison tokens in LQL string values must remain literal data."""

import operator
import sqlite3

import pytest

from lateralus_lang.query_engine import Query, lql


OPERATORS = {
    "==": operator.eq,
    "!=": operator.ne,
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
}


@pytest.mark.parametrize("comparison", OPERATORS)
@pytest.mark.parametrize("literal_operator", OPERATORS)
@pytest.mark.parametrize("quote", ["'", '"'])
def test_comparison_uses_operator_outside_quoted_literal(comparison, literal_operator, quote):
    value = f"a{literal_operator}b"
    rows = [{"tag": value}, {"tag": "ordinary"}, {"tag": "0"}]
    expected = [row for row in rows if OPERATORS[comparison](row["tag"], value)]
    condition = f"tag {comparison} {quote}{value}{quote}"

    assert Query().from_(rows).where(condition).execute() == expected


@pytest.mark.parametrize("literal_operator", OPERATORS)
@pytest.mark.parametrize("quote", ["'", '"'])
def test_like_treats_comparison_operator_as_literal(literal_operator, quote):
    value = f"a{literal_operator}b"
    rows = [{"tag": value}, {"tag": "ordinary"}]
    condition = f"tag LIKE {quote}{value}{quote}"

    assert Query().from_(rows).where(condition).execute() == [rows[0]]


@pytest.mark.parametrize("literal_operator", OPERATORS)
@pytest.mark.parametrize("quote", ["'", '"'])
def test_in_treats_comparison_operator_as_literal(literal_operator, quote):
    value = f"a{literal_operator}b"
    rows = [{"tag": value}, {"tag": "ordinary"}, {"tag": "other"}]
    condition = f"tag IN ({quote}{value}{quote}, {quote}ordinary{quote})"

    assert Query().from_(rows).where(condition).execute() == rows[:2]


@pytest.mark.parametrize(
    "condition",
    ["tag != 'a==b'", "tag LIKE 'a==b'", "tag IN ('a==b', 'ordinary')", "tag < 'a>=b'"],
)
def test_public_lql_results_match_sqlite(condition):
    rows = [{"id": 1, "tag": "a==b"}, {"id": 2, "tag": "ordinary"}]
    statement = "SELECT id FROM items WHERE " + condition
    with sqlite3.connect(":memory:") as connection:
        connection.execute("CREATE TABLE items (id INTEGER, tag TEXT)")
        connection.executemany("INSERT INTO items VALUES (:id, :tag)", rows)
        expected = [{"id": row[0]} for row in connection.execute(statement)]

    assert lql(statement, {"items": rows}) == expected


def test_literal_can_contain_the_other_quote_style():
    rows = [{"tag": 'a"==b'}, {"tag": "ordinary"}]

    assert Query().from_(rows).where("tag != 'a\"==b'").execute() == [rows[1]]


def test_adjacent_numeric_comparison_and_dotted_field_still_work():
    rows = [{"user": {"score": 2}}, {"user": {"score": 1}}]

    assert Query().from_(rows).where("user.score>=2").execute() == [rows[0]]
