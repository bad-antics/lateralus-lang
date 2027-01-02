"""Tests for lateralus_lang.ltlcfg.Config reserved-name handling (#3643)."""
import pytest

from lateralus_lang.ltlcfg import parse_config


class TestConfigReservedNames:
    def test_data_field_does_not_overwrite_internal_mapping(self):
        cfg = parse_config(
            '[server]\n_data: str = "cache"\nport: int = 8080')
        assert cfg.get("server.port") == 8080
        assert cfg.server.to_dict() == {"_data": "cache", "port": 8080}
        assert cfg["server"]["_data"] == "cache"
        assert cfg.get("server._data") == "cache"

    def test_get_section_does_not_shadow_get_method(self):
        cfg = parse_config('[get]\nport: int = 8080')
        assert cfg.get("get.port") == 8080
        assert cfg["get"] == {"port": 8080}

    def test_to_dict_field_does_not_shadow_to_dict(self):
        cfg = parse_config(
            '[server]\nto_dict: str = "x"\nport: int = 8080')
        assert cfg.get("server.port") == 8080
        assert cfg.server.to_dict() == {"to_dict": "x", "port": 8080}
        assert cfg["server"]["to_dict"] == "x"

    def test_dunder_dict_field_does_not_break_loading(self):
        cfg = parse_config(
            '[server]\n__dict__: str = "x"\nport: int = 8080')
        assert cfg.get("server.port") == 8080
        assert cfg.server.to_dict() == {"__dict__": "x", "port": 8080}

    def test_data_section_is_bracket_accessible(self):
        cfg = parse_config('[_data]\nport: int = 8080')
        assert cfg.get("_data.port") == 8080
        assert cfg["_data"] == {"port": 8080}

    def test_ordinary_dot_access_unchanged(self):
        cfg = parse_config(
            '[server]\nhost: str = "example.com"\nport: int = 8080')
        assert cfg.server.host == "example.com"
        assert cfg.server.port == 8080
        assert cfg.server.to_dict() == {
            "host": "example.com", "port": 8080}
