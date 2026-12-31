"""
tests/test_ltlcfg_allow_extra.py ─  ConfigSchema allow_extra regression (#3039)
A section declared with allow_extra=False must reject keys that are not
declared in the schema (e.g. a misspelled field), while allow_extra=True
must still accept them. Previously allow_extra was a no-op: validate() only
checked declared fields and never rejected extras, so a misspelled 'workres'
was silently accepted and the default used.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest

from lateralus_lang.ltlcfg import ConfigError, ConfigSchema, parse_config


def _schema(allow_extra: bool) -> ConfigSchema:
    schema = ConfigSchema()
    schema.section("render", allow_extra=allow_extra).field("workers", "int", default=4)
    return schema


class TestAllowExtra:
    def test_declared_key_uses_value(self):
        # #3039 — a correctly-spelled field is used.
        cfg = parse_config("[render]\nworkers = 8", _schema(False))
        assert cfg.render.workers == 8

    def test_allow_extra_true_accepts_unknown_key(self):
        # #3039 — with allow_extra=True the unknown key is kept and the
        # default is used for the declared field.
        cfg = parse_config("[render]\nworkres = 8", _schema(True))
        assert cfg.render.workers == 4
        assert cfg["render"]["workres"] == 8

    def test_allow_extra_false_rejects_unknown_key(self):
        # #3039 — with allow_extra=False a misspelled field must raise,
        # identifying the section and the offending key.
        with pytest.raises(ConfigError) as exc:
            parse_config("[render]\nworkres = 8", _schema(False))
        msg = str(exc.value)
        assert "[render]" in msg
        assert "workres" in msg

    def test_allow_extra_false_rejects_multiple_unknown_keys(self):
        with pytest.raises(ConfigError) as exc:
            parse_config("[render]\nworkres = 8\nfoo = 1", _schema(False))
        msg = str(exc.value)
        assert "workres" in msg and "foo" in msg

    def test_allow_extra_true_keeps_declared_default(self):
        cfg = parse_config("[render]\nworkres = 8", _schema(True))
        assert cfg["render"]["workers"] == 4
