from lateralus_lang.ltlcfg import _parse_list_literal


def test_list_quotes_and_escaped_backslashes():
    assert _parse_list_literal(r'["a\"b", "c"]') == ['a"b', "c"]
    assert _parse_list_literal(r"['it\'s, ok', 2]") == ["it's, ok", 2]
    assert _parse_list_literal(r'["dir\\", "next"]') == ["dir\\", "next"]
    assert _parse_list_literal(r'["a\q", 3]') == [r"a\q", 3]
