from pathlib import Path

from lateralus_lang.codegen.python import transpile_to_python
from lateralus_lang.parser import parse


def _load_add_days():
    source_path = Path(__file__).parents[1] / "stdlib" / "datetime.ltl"
    source = source_path.read_text(encoding="utf-8")
    source = (source[source.index("pub fn is_leap_year"):source.index("pub fn days_in_year")]
              + source[source.index("pub fn add_days"):source.index("pub fn add_hours")])
    source = source.replace('return {"year":', 'let ykey = "year"\n    return {ykey:')
    namespace = {}
    exec(transpile_to_python(parse(source)), namespace)
    return namespace["add_days"]


def test_add_days_preserves_milliseconds():
    add_days = _load_add_days()
    stamp = {"year": 2024, "month": 2, "day": 29,
             "hour": 23, "minute": 59, "second": 58, "ms": 417}
    for offset in (-1, 0, 1):
        result = add_days(stamp, offset)
        assert result["ms"] == 417
        assert result["hour"] == stamp["hour"]
        assert result["minute"] == stamp["minute"]
        assert result["second"] == stamp["second"]
    assert stamp["ms"] == 417


def test_add_days_defaults_missing_milliseconds_to_zero():
    add_days = _load_add_days()
    stamp = {"year": 2024, "month": 1, "day": 1,
             "hour": 0, "minute": 0, "second": 0}
    assert add_days(stamp, 0)["ms"] == 0
