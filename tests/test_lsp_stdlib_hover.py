"""Tests for stdlib hover in the LSP server (lsp-hover-signatures bounty).

Hovering a stdlib function name must show its signature plus the first
docstring line, parsed from stdlib/*.ltl at startup — no data files.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lateralus_lang.lsp_server import (
    TextDocument,
    build_stdlib_index,
    get_hover,
    parse_stdlib_source,
)


def _doc_with(word: str) -> TextDocument:
    text = f"fn main() {{\n    let x = {word}(1)\n}}\n"
    return TextDocument("file:///test.ltl", "lateralus", 1, text)


def _hover_value(word: str):
    doc = _doc_with(word)
    # cursor inside the word on line 1 (0-based)
    col = doc.get_line(1).index(word) + 1
    result = get_hover(doc, 1, col)
    if result is None:
        return None
    return result["contents"]["value"]


class TestParseStdlibSource(unittest.TestCase):
    def test_extracts_signature_and_first_doc_line(self):
        src = (
            "/// Encode a string to base64.\n"
            "///\n"
            "/// Longer details here.\n"
            "pub fn encode(data: str) -> str {\n"
            "    return data\n"
            "}\n"
        )
        entries = parse_stdlib_source(src, "base64")
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["name"], "encode")
        self.assertEqual(e["module"], "base64")
        self.assertEqual(e["signature"], "fn encode(data: str) -> str")
        self.assertEqual(e["doc"], "Encode a string to base64.")

    def test_multiline_signature_is_joined(self):
        src = (
            "pub fn method_frame(channel: int, class_id: int,\n"
            "                    method_id: int) -> list {\n"
            "    return []\n"
            "}\n"
        )
        entries = parse_stdlib_source(src, "amqp")
        self.assertEqual(len(entries), 1)
        self.assertEqual(
            entries[0]["signature"],
            "fn method_frame(channel: int, class_id: int, "
            "method_id: int) -> list")
        self.assertEqual(entries[0]["doc"], "")

    def test_indented_fns_are_not_top_level(self):
        src = (
            "pub fn outer() -> int {\n"
            "    fn inner() -> int { return 1 }\n"
            "    return inner()\n"
            "}\n"
        )
        entries = parse_stdlib_source(src, "m")
        self.assertEqual([e["name"] for e in entries], ["outer"])

    def test_plain_comment_is_not_a_docstring(self):
        src = (
            "// an ordinary comment\n"
            "pub fn f() -> int { return 1 }\n"
        )
        entries = parse_stdlib_source(src, "m")
        self.assertEqual(entries[0]["doc"], "")


class TestRealStdlibIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = build_stdlib_index()

    def test_index_is_populated(self):
        # 138 modules, ~1,880 top-level fns at time of writing.
        self.assertGreater(len(self.index), 1000)

    def test_known_function_base64_encode(self):
        entries = self.index.get("encode", [])
        b64 = [e for e in entries if e["module"] == "base64"]
        self.assertTrue(b64, "base64.encode missing from index")
        self.assertEqual(b64[0]["signature"],
                         "fn encode(data: str) -> str")
        self.assertEqual(b64[0]["doc"], "Encode a string to base64.")

    def test_duplicate_names_keep_all_modules(self):
        modules = {e["module"] for e in self.index.get("build", [])}
        self.assertTrue(
            {"aho_corasick", "merkle", "suffix_array"} <= modules)


class TestHover(unittest.TestCase):
    def test_hover_stdlib_function(self):
        value = _hover_value("encode")
        self.assertIsNotNone(value)
        self.assertIn("fn encode(data: str) -> str", value)
        self.assertIn("Encode a string to base64.", value)
        self.assertIn("stdlib · base64", value)

    def test_hover_builtin_still_wins(self):
        value = _hover_value("println")
        self.assertIsNotNone(value)
        self.assertIn("fn println(value: any)", value)

    def test_hover_unknown_word_is_none(self):
        self.assertIsNone(_hover_value("definitely_not_a_function_xyz"))


if __name__ == "__main__":
    unittest.main()
