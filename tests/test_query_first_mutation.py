from lateralus_lang.query_engine import Query


def test_first_does_not_mutate_unbounded_query():
    rows = [{"id": 1}, {"id": 2}]
    query = Query().from_(rows)

    assert query.first() == rows[0]
    assert query.count() == 2


def test_first_respects_and_preserves_zero_limit():
    rows = [{"id": 1}, {"id": 2}]
    query = Query().from_(rows).limit(0)

    assert query.first() is None
    assert query.execute() == []
