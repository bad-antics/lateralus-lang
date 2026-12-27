from lateralus_lang.query_engine import lql


def test_like_empty_pattern_matches_only_empty_string():
    items = [
        {"id": 1, "sku": ""},
        {"id": 2, "sku": "A"},
        {"id": 3, "sku": None},
        {"id": 4},
        {"id": 5, "sku": 0},
        {"id": 6, "sku": False},
    ]
    result = lql("SELECT id FROM items WHERE sku LIKE '' ORDER BY id", {"items": items})
    assert result == [{"id": 1}]


def test_like_non_empty_pattern_keeps_wildcards():
    items = [{"id": 1, "sku": "A-1"}, {"id": 2, "sku": "B-2"}]
    result = lql("SELECT id FROM items WHERE sku LIKE 'A%' ORDER BY id", {"items": items})
    assert result == [{"id": 1}]
