import pytest

from lateralus_lang.ltlcfg import ConfigError, ConfigSchema, parse_config


def test_strict_section_rejects_unknown_fields():
    schema = ConfigSchema()
    schema.section("render", allow_extra=False).field("workers", "int", default=4)
    with pytest.raises(ConfigError, match=r"\[render\].*workres"):
        parse_config("[render]\nworkres = 8", schema)
    assert parse_config("[render]\nworkers = 8", schema).render.workers == 8


def test_extra_fields_are_preserved_when_allowed():
    schema = ConfigSchema()
    schema.section("render", allow_extra=True).field("workers", "int", default=4)
    config = parse_config("[render]\nworkres = 8", schema)
    assert config["render"] == {"workres": 8, "workers": 4}
