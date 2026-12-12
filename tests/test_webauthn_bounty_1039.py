import unittest
from pathlib import Path

from lateralus_lang.compiler import Compiler, Target

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "stdlib" / "webauthn.ltl"


def load_webauthn():
    result = Compiler().compile_source(
        SOURCE.read_text(encoding="utf-8"),
        target=Target.PYTHON,
        filename=str(SOURCE),
    )
    if not result.ok:
        raise AssertionError("\n".join(str(error) for error in result.errors))
    namespace = {"__name__": "webauthn_under_test"}
    exec(compile(result.python_src, str(SOURCE), "exec"), namespace)
    namespace["keys"] = lambda mapping: list(mapping.keys())
    return namespace


class TestWebauthnBounty1039(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.webauthn = load_webauthn()

    def verify(self, client_data, expected_token_binding_status=""):
        return self.webauthn["verify_client_data"](
            client_data,
            "webauthn.get",
            "chg",
            "https://example.com",
            expected_token_binding_status,
        )

    def test_verify_client_data_reports_missing_challenge_and_origin(self):
        self.assertEqual(
            self.verify({"type": "webauthn.get"}, "present"),
            [False, "missing challenge"],
        )
        self.assertEqual(
            self.verify({"type": "webauthn.get", "challenge": "chg"}, "present"),
            [False, "missing origin"],
        )

    def test_verify_client_data_rejects_missing_token_binding(self):
        client_data = {
            "type": "webauthn.get",
            "challenge": "chg",
            "origin": "https://example.com",
        }
        self.assertEqual(self.verify(client_data, "present"), [False, "missing tokenBinding"])
        self.assertEqual(self.verify(client_data), [True, "ok"])

    def test_verify_client_data_checks_present_token_binding_status(self):
        client_data = {
            "type": "webauthn.get",
            "challenge": "chg",
            "origin": "https://example.com",
            "tokenBinding": {"status": "absent"},
        }
        self.assertEqual(
            self.verify(client_data, "present"),
            [False, "tokenBinding.status mismatch"],
        )

    def test_parse_authenticator_data_rejects_short_attested_buffer(self):
        buf = [0] * 32 + [0x40] + [0, 0, 0, 7] + [0] * 3
        parsed = self.webauthn["parse_authenticator_data"](buf)
        self.assertEqual(parsed["ok"], False)

    def test_parse_authenticator_data_rejects_declared_id_len_overrun(self):
        buf = [0] * 32 + [0x40] + [0, 0, 0, 7] + [0] * 16 + [0, 5] + [0, 9]
        parsed = self.webauthn["parse_authenticator_data"](buf)
        self.assertEqual(parsed["ok"], False)

    def test_parse_authenticator_data_accepts_complete_attested_buffer(self):
        buf = (
            [0] * 32
            + [0x40]
            + [0, 0, 0, 7]
            + list(range(16))
            + [0, 3]
            + [1, 2, 3]
            + [9, 8, 7]
        )
        parsed = self.webauthn["parse_authenticator_data"](buf)
        self.assertEqual(parsed["ok"], True)
        self.assertEqual(parsed["credential_id"], [1, 2, 3])
        self.assertEqual(parsed["cose_public_key"], [9, 8, 7])


if __name__ == "__main__":
    unittest.main()
