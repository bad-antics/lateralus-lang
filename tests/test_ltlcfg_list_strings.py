"""
tests/test_ltlcfg_list_strings.py ─  ltlcfg list-string round-trip (#2992)
Saving and reloading a list of labels used to change their text: the list
parser stripped all leading/trailing quote characters, so a decade label
lost its leading apostrophe ('90s -> 90s) and a quoted word lost its quotes
("'Sale'" -> Sale). The same string survives as a scalar. List items must
retain all their punctuation, just like the scalar title.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lateralus_lang.ltlcfg import dump_config, parse_config


def _roundtrip(cfg):
    return parse_config(dump_config(cfg)).to_dict()


class TestListStrings:
    def test_inner_apostrophe_preserved(self):
        # #2992 — a leading apostrophe must survive save + reload.
        cfg = {"copy": {"labels": ["'90s", "dogs'", "'Sale'", '"OK"', ""]}}
        rt = _roundtrip(cfg)
        assert rt["copy"]["labels"] == ["'90s", "dogs'", "'Sale'", '"OK"', ""]

    def test_matches_scalar_title(self):
        # #2992 — a list item must round-trip exactly like the scalar title.
        cfg = {"copy": {"title": "'Sale'", "labels": ["'Sale'"]}}
        rt = _roundtrip(cfg)
        assert rt["copy"]["labels"][0] == rt["copy"]["title"]

    def test_plain_strings_unaffected(self):
        # Plain (no inner-quote) strings must still round-trip unchanged.
        cfg = {"copy": {"labels": ["hello", "world", ""]}}
        rt = _roundtrip(cfg)
        assert rt["copy"]["labels"] == ["hello", "world", ""]

    def test_numbers_and_bools_unaffected(self):
        cfg = {"copy": {"labels": [1, 2.5, True, False, "text"]}}
        rt = _roundtrip(cfg)
        assert rt["copy"]["labels"] == [1, 2.5, True, False, "text"]
