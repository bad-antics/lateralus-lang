import pytest

from lateralus_lang.ltlcfg import ConfigError, _parse_value


def test_declared_type_precedes_inference(monkeypatch):
    monkeypatch.setenv("PORT_ID", "0012")
    assert _parse_value("${PORT_ID}", "str") == "0012"
    assert _parse_value("true", "str") == "true"
    assert _parse_value('"12"', "int") == 12
    assert _parse_value("0", "bool") is False
    with pytest.raises(ConfigError):
        _parse_value("true", "int")


def test_untyped_values_still_use_inference():
    assert _parse_value("123") == 123
    assert _parse_value("true", "any") is True
