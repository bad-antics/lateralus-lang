import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from lateralus_lang.compiler import Compiler, Target

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "stdlib" / "saml.ltl"


def load_saml():
    result = Compiler().compile_source(
        SOURCE.read_text(encoding="utf-8"),
        target=Target.PYTHON,
        filename=str(SOURCE),
    )
    if not result.ok:
        raise AssertionError("\n".join(str(error) for error in result.errors))
    namespace = {"__name__": "saml_under_test"}
    with patch.dict(sys.modules, {"oauth2": types.ModuleType("oauth2")}):
        exec(compile(result.python_src, str(SOURCE), "exec"), namespace)
    namespace["index_of"] = lambda value, needle: value.find(needle)
    namespace["char_at"] = lambda value, index: value[index] if 0 <= index < len(value) else ""
    namespace["keys"] = lambda mapping: list(mapping.keys())
    namespace["base64_encode"] = lambda value: "ENC"
    namespace["oauth2_strip_padding"] = lambda value: value
    namespace["oauth2_form_encode"] = lambda params: "&".join(
        f"{key}={value}" for key, value in params.items()
    )
    return namespace


class TestSamlBounty1041(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saml = load_saml()

    def test_between_tags_accepts_prefixed_nameid_with_attributes(self):
        xml = (
            '<samlp:Response xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion">'
            '<saml:Assertion>'
            '<saml:NameID Format="urn:oasis:names:tc:SAML:2.0:nameid-format:transient" '
            'SPNameQualifier="urn:sp">alice@example.com</saml:NameID>'
            '</saml:Assertion></samlp:Response>'
        )
        self.assertEqual(self.saml["between_tags"](xml, "NameID"), "alice@example.com")
        parsed = self.saml["parse_response"](xml)
        self.assertEqual(parsed["name_id"], "alice@example.com")

    def test_between_tags_accepts_unprefixed_nameid_with_whitespace(self):
        xml = '<NameID Format="transient"\n  SPNameQualifier="urn:sp">bob@example.com</NameID>'
        self.assertEqual(self.saml["between_tags"](xml, "NameID"), "bob@example.com")

    def test_attr_of_rejects_missing_tag_end_and_missing_quote(self):
        self.assertEqual(self.saml["attr_of"]('<saml:Response ID="r-1', "Response", "ID"), "")
        self.assertEqual(self.saml["attr_of"]('<saml:Response ID="r-1>', "Response", "ID"), "")

    def test_redirect_binding_url_uses_query_separator(self):
        xml = "<x/>"
        destination = "https://idp.example.com/sso?tenant=acme"
        url = self.saml["redirect_binding_url"](xml, None, "relay-1", destination)
        self.assertEqual(
            url,
            "https://idp.example.com/sso?tenant=acme&SAMLRequest=ENC&RelayState=relay-1",
        )
        self.assertEqual(url.count("?"), 1)
        plain = self.saml["redirect_binding_url"](xml, None, "", "https://idp.example.com/sso")
        self.assertTrue(plain.startswith("https://idp.example.com/sso?SAMLRequest=ENC"))


if __name__ == "__main__":
    unittest.main()
