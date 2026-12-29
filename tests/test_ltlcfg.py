"""
tests/test_ltlcfg.py  -  Config schema default isolation tests
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.ltlcfg import ConfigSchema, parse_config


class TestDefaultIsolation:
    """Regression tests for issue #2858: reusing a ConfigSchema shared
    mutable list defaults across independent parses."""

    def _schema(self):
        schema = ConfigSchema()
        schema.section("export").field("columns", "list", default=["date"])
        return schema

    def test_sibling_parse_not_mutated(self):
        schema = self._schema()
        first = parse_config("[export]", schema)
        second = parse_config("[export]", schema)
        first.export.columns.append("cost")
        assert second.export.columns == ["date"]

    def test_fresh_parse_not_mutated(self):
        schema = self._schema()
        first = parse_config("[export]", schema)
        first.export.columns.append("cost")
        fresh = parse_config("[export]", schema)
        assert fresh.export.columns == ["date"]

    def test_default_is_deep_copied(self):
        schema = self._schema()
        c1 = parse_config("[export]", schema)
        c1.export.columns.append("cost")
        c2 = parse_config("[export]", schema)
        assert c2.export.columns == ["date"]
        assert parse_config("[export]", schema).export.columns == ["date"]
