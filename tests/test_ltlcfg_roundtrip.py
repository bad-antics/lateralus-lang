"""Regression tests for ltlcfg dump_config -> parse_config round-trips.

Covers issue #3384 (display labels containing quotes and '#') and issue
#3389 (keys containing '=').
"""
from __future__ import annotations

import pytest

from lateralus_lang.ltlcfg import ConfigError, dump_config, parse_config


def test_label_with_hash_and_quotes_round_trips():
    src = """[display]
title = 'Platform "#2" open'  # sign text
line = 2
"""
    expected = {"display": {"title": 'Platform "#2" open', "line": 2}}
    cfg = parse_config(src)
    assert cfg.to_dict() == expected
    for typed in (True, False):
        restored = parse_config(dump_config(cfg, include_types=typed)).to_dict()
        assert restored == expected


@pytest.mark.parametrize(
    "value",
    [
        'Platform "#2" open',
        "plain # hash",
        'quote " and \' mixed',
        "back\\slash",
        "line1\nline2",
        "tab\there",
        "",
    ],
)
def test_string_values_round_trip(value):
    cfg = {"s": {"v": value}}
    assert parse_config(dump_config(cfg)).to_dict() == cfg
    assert parse_config(dump_config(cfg, include_types=False)).to_dict() == cfg


def test_list_of_strings_round_trips():
    cfg = {"s": {"v": ['a "quoted"', "b # hash", "c"]}}
    assert parse_config(dump_config(cfg)).to_dict() == cfg


def test_key_with_equals_rejected_explicitly():
    with pytest.raises(ConfigError, match="dump_config cannot represent key"):
        dump_config({"sec": {"a = b": 123}})
