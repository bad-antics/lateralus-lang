from lateralus_lang.query_engine import Query, lql

def test_group_by_preserves_explicit_group_field():
    rows = [{"_group": "ops", "day": 1}]
    sql = "SELECT _group, day FROM events WHERE _group = 'ops' GROUP BY _group, day"
    grouped = lql(sql, {"events": rows})
    assert grouped == rows
    assert lql(sql, {"events": grouped}) == rows


def test_group_by_keeps_implicit_composite_key():
    rows = [{"dept": "ops", "day": 1}]
    grouped = Query().from_(rows).group_by("dept", "day").execute()
    assert grouped[0]["_group"] == ("ops", 1)
