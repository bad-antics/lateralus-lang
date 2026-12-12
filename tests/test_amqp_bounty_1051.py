"""Regression tests for stdlib/amqp.ltl bounty #1051."""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


def _load_amqp():
    from lateralus_lang.compiler import Compiler, Target

    result = Compiler().compile_file(str(ROOT / "stdlib" / "amqp.ltl"),
                                     target=Target.PYTHON)
    assert result.ok, [e.message for e in result.errors]
    scope = {
        "__builtins__": __builtins__,
        "bytes_of": lambda s: list(s.encode("utf-8")),
        "char_at": lambda s, i: s[i],
        "index_of": lambda s, sub: s.find(sub),
    }
    exec(result.python_src, scope)
    return scope


def test_enc_short_str_rejects_length_over_255():
    amqp = _load_amqp()
    with pytest.raises(ValueError):
        amqp["enc_short_str"]("a" * 256)


def test_enc_short_str_keeps_255_byte_payload():
    amqp = _load_amqp()
    encoded = amqp["enc_short_str"]("a" * 255)
    assert encoded[0] == 255
    assert len(encoded) == 256


def test_enc_short_str_uses_utf8_byte_length():
    amqp = _load_amqp()
    assert amqp["enc_short_str"]("café")[0] == 5


def test_dec_short_str_rejects_truncated_buffer():
    amqp = _load_amqp()
    assert amqp["dec_short_str"]([10, 65, 66], 0) is None


def test_dec_long_str_rejects_truncated_buffer():
    amqp = _load_amqp()
    assert amqp["dec_long_str"]([0, 0, 0, 10, 65, 66], 0) is None


def test_dec_short_str_rejects_truncated_length_prefix():
    amqp = _load_amqp()
    assert amqp["dec_short_str"]([10], 0) is None
    assert amqp["dec_long_str"]([0, 0], 0) is None


def test_dec_short_str_decodes_utf8():
    amqp = _load_amqp()
    assert amqp["dec_short_str"]([5, 0x63, 0x61, 0x66, 0xC3, 0xA9], 0) == ["café", 6]


def test_dec_long_str_decodes_utf8():
    amqp = _load_amqp()
    encoded = amqp["enc_long_str"]("café 😀")
    assert amqp["dec_long_str"](encoded, 0) == ["café 😀", len(encoded)]


def test_dec_short_str_rejects_invalid_utf8():
    amqp = _load_amqp()
    assert amqp["dec_short_str"]([2, 0xC3, 0x28], 0) is None
