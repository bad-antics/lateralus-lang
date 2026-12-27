from lateralus_lang.query_engine import lql


def test_order_by_wrap_after_comma():
    rows = [{"id": 2, "score": 9}, {"id": 1, "score": 9}]
    for sep in (" ", "\n  ", "\r\n  "):
        sql = f"SELECT id FROM scores ORDER BY score DESC,{sep}id ASC LIMIT 1"
        assert lql(sql, {"scores": rows}) == [{"id": 1}]
