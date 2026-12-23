import pytest
from lateralus_lang.ltlcfg import ConfigError, ConfigSchema, parse_config


def test_schema_int_port_rejects_non_integers():
    schema = ConfigSchema()
    schema.section("server").field("port", "int", min_value=1, max_value=65535)
    for valid, expected in [("1", 1), ("8080", 8080), ("65535", 65535)]:
        cfg = parse_config(f"[server]\nport = {valid}", schema).to_dict()
        assert cfg["server"]["port"] == expected
        assert type(cfg["server"]["port"]) is int
    for invalid in ["0", "65536", '"oops"', '"NaN"', "true", "1.5"]:
        with pytest.raises(ConfigError):
            parse_config(f"[server]\nport = {invalid}", schema)
