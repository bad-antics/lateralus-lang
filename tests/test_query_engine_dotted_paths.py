from lateralus_lang.query_engine import lql, parse_lql


def test_keyword_segments_in_dotted_field_paths():
    rows = [{"id": 1, "meta": {"order": 2, "group": 1}}, {"id": 2, "meta": {"order": 1, "group": 2}}]

    assert lql("SELECT * FROM shipments WHERE meta.order = 1", {"shipments": rows}) == [rows[1]]
    assert lql("SELECT * FROM teams ORDER BY meta.group DESC LIMIT 1", {"teams": rows}) == [rows[1]]


def test_dotted_keywords_do_not_terminate_real_clauses():
    statement = parse_lql(
        "SELECT meta.where, meta.from FROM events WHERE meta.group = 1 "
        "GROUP BY meta.having ORDER BY meta.where DESC"
    )

    assert statement.source_name == "events"
    assert statement.columns == ["meta.where", "meta.from"]
    assert statement.where_clause == "meta.group = 1"
    assert statement.group_by == ["meta.having"]
    assert statement.order_by == [("meta.where", True)]
