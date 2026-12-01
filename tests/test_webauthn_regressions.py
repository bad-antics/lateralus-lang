from pathlib import Path

from lateralus_lang.compiler import Compiler, Target


def _webauthn_module():
    source = (Path(__file__).parent.parent / "stdlib" / "webauthn.ltl").read_text()
    result = Compiler().compile_source(source, target=Target.PYTHON, filename="webauthn.ltl")
    assert result.ok, [error.message for error in result.errors]
    namespace = {}
    exec(result.python_src, namespace)
    return namespace


def test_parse_authenticator_data_rejects_truncated_attested_data():
    parse = _webauthn_module()["parse_authenticator_data"]
    assert parse([0] * 36)["ok"] is False
    assert parse([0] * 32 + [0x40, 0, 0, 0, 0] + [0] * 3)["ok"] is False

    buf = [0] * 32 + [0x40, 0, 0, 0, 0] + [0] * 16 + [0, 4]
    assert parse(buf)["ok"] is False


def test_verify_client_data_rejects_missing_required_fields():
    verify = _webauthn_module()["verify_client_data"]
    assert verify({"type": "webauthn.get"}, "webauthn.get", "chg", "https://example.com", "") == [False, "missing challenge"]
    assert verify({"type": "webauthn.get", "challenge": "chg"}, "webauthn.get", "chg", "https://example.com", "") == [False, "missing origin"]
    client_data = {"type": "webauthn.get", "challenge": "chg", "origin": "https://example.com"}
    assert verify(client_data, "webauthn.get", "chg", "https://example.com", "present") == [False, "missing tokenBinding"]
