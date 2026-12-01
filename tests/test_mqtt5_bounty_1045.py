from pathlib import Path

import pytest

from lateralus_lang.compiler import Compiler, Target

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def mqtt5():
    source = (ROOT / "stdlib" / "mqtt5.ltl").read_text()
    result = Compiler().compile_source(source, target=Target.PYTHON, filename="stdlib/mqtt5.ltl")
    assert result.ok, [e.message for e in result.errors]
    namespace = {}
    exec(result.python_src, namespace)
    return namespace


def test_truncated_varints_return_nil(mqtt5):
    assert mqtt5["dec_varint"]([0x30], 1) is None
    assert mqtt5["dec_varint"]([0x30, 0x80], 1) is None
    assert mqtt5["parse_packet"]([0x30], 0) is None
    assert mqtt5["parse_packet"]([0x30, 0x80], 0) is None


def test_varint_limit(mqtt5):
    assert mqtt5["dec_varint"]([0x80, 0x80, 0x80, 0x80, 0x01], 0) is None
    assert mqtt5["dec_varint"]([0xFF, 0xFF, 0xFF, 0x7F], 0) == [268435455, 4]


def test_multibyte_utf8_decoded(mqtt5):
    assert mqtt5["dec_utf8"]([0x00, 0x05, 0x63, 0x61, 0x66, 0xC3, 0xA9], 0) == ["café", 7]
    assert mqtt5["dec_utf8"]([0x00, 0x04, 0xF0, 0x9F, 0x98, 0x80], 0) == ["😀", 6]
