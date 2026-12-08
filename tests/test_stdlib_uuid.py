"""Test actual emitted UUID functions and the tutorial example."""
from pathlib import Path

import pytest
from lateralus_lang.compiler import Compiler, Target

ROOT = Path(__file__).resolve().parent.parent


def compile_module(target=Target.PYTHON, extra=""):
    source = (ROOT / "stdlib/uuid.ltl").read_text(encoding="utf-8")
    result = Compiler().compile_source(source + extra, target=target)
    assert result.ok, result.errors
    return result


@pytest.fixture(scope="module")
def uuid_module():
    namespace = {"__name__": "uuid_tutorial_test"}
    exec(compile_module().python_src, namespace)
    return namespace


@pytest.mark.parametrize("target", [Target.PYTHON, Target.JAVASCRIPT, Target.C])
def test_source_generation(target):
    compile_module(target)


@pytest.mark.parametrize("value,valid,expected", [
    ("6ba7b810-9dad-11d1-80b4-00c04fd430c8", True, 1),
    ("550e8400-e29b-41d4-a716-446655440000", True, 4),
    ("00000000-0000-0000-0000-000000000000", True, 0),
    ("550e8400e29b41d4a716446655440000", False, 0),
    ("short", False, 0),
])
def test_vectors(uuid_module, value, valid, expected):
    assert uuid_module["is_valid"](value) is valid
    assert uuid_module["version"](value) == expected


def test_nil_uuid(uuid_module):
    assert uuid_module["nil_uuid"]() == "00000000-0000-0000-0000-000000000000"


def test_namespaces(uuid_module):
    expected = {
        "NAMESPACE_DNS": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
        "NAMESPACE_URL": "6ba7b811-9dad-11d1-80b4-00c04fd430c8",
        "NAMESPACE_OID": "6ba7b812-9dad-11d1-80b4-00c04fd430c8",
        "NAMESPACE_X500": "6ba7b814-9dad-11d1-80b4-00c04fd430c8",
    }
    assert {key: uuid_module[key] for key in expected} == expected


def test_tutorial_example(capsys):
    text = (ROOT / "docs/blog/uuid-tutorial.ltlml").read_text(encoding="utf-8")
    example = text.split("\x60\x60\x60lateralus\n", 1)[1].split("\x60\x60\x60", 1)[0]
    result = compile_module(extra="\n" + example)
    exec(result.python_src, {"__name__": "uuid_tutorial_test"})
    assert capsys.readouterr().out.splitlines() == [
        "True", "4", "00000000-0000-0000-0000-000000000000",
    ]
