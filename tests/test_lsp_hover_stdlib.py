"""Hover for stdlib functions: signature + first doc line, from stdlib/*.ltl."""
from __future__ import annotations

import pytest

from lateralus_lang import lsp_server
from lateralus_lang.lsp_server import TextDocument, get_hover, stdlib_index


@pytest.fixture()
def fake_stdlib(tmp_path, monkeypatch):
    """Point the index at a throwaway stdlib directory."""
    stdlib = tmp_path / "stdlib"
    stdlib.mkdir()
    (stdlib / "text.ltl").write_text(
        "\n".join(
            [
                "// ===========================================",
                "// text helpers",
                "// ===========================================",
                "",
                "/// Encode a string to base64.",
                "pub fn encode(data: str) -> str {",
                '    return data',
                "}",
                "",
                "/// Split a string into words.",
                "/// Second line is not the summary.",
                "fn words(text: str, sep: str = \" \") -> list {",
                "    return []",
                "}",
                "",
                "pub fn undocumented(x: int) -> int {",
                "    return x",
                "}",
                "",
                "/// First definition wins.",
                "fn overloaded(a: int) -> int {",
                "    return a",
                "}",
                "",
                "/// Second definition of the same name.",
                "fn overloaded(a: int, b: int) -> int {",
                "    return a",
                "}",
            ]
        ),
        encoding="utf-8",
    )
    (stdlib / "broken.ltl").write_bytes(b"/// bad bytes\nfn \xff\xfe broken( {\n")
    monkeypatch.setattr(lsp_server, "_stdlib_dir", lambda: stdlib)
    stdlib_index.cache_clear()
    yield stdlib
    stdlib_index.cache_clear()


def _doc(text: str) -> TextDocument:
    return TextDocument(uri="file:///t.ltl", language_id="lateralus", version=1, text=text)


def _hover_value(text: str, character: int) -> str:
    hover = get_hover(_doc(text), 0, character)
    assert hover is not None, "expected a hover result"
    return hover["contents"]["value"]


def test_hover_shows_signature_and_first_doc_line(fake_stdlib):
    value = _hover_value('let x = encode("hi")', 10)
    assert "```lateralus\nfn encode(data: str) -> str\n```" in value
    assert "Encode a string to base64." in value
    assert "stdlib/text.ltl" in value


def test_hover_uses_only_the_first_doc_line(fake_stdlib):
    value = _hover_value("let w = words(text)", 10)
    assert "Split a string into words." in value
    assert "Second line is not the summary." not in value


def test_default_arguments_are_kept_verbatim(fake_stdlib):
    value = _hover_value("let w = words(text)", 10)
    assert 'fn words(text: str, sep: str = " ") -> list' in value


def test_function_without_doc_still_hovers(fake_stdlib):
    value = _hover_value("let y = undocumented(1)", 10)
    assert "fn undocumented(x: int) -> int" in value
    assert "```lateralus\nfn undocumented" in value
    assert "stdlib/text.ltl" in value


def test_duplicate_name_shows_every_definition(fake_stdlib):
    value = _hover_value("let z = overloaded(1)", 10)
    assert "fn overloaded(a: int) -> int" in value
    assert "fn overloaded(a: int, b: int) -> int" in value
    assert "First definition wins." in value
    assert "Second definition of the same name." in value
    assert value.count("stdlib/text.ltl") == 2


def test_unknown_word_returns_none(fake_stdlib):
    assert get_hover(_doc("let q = not_in_stdlib(1)"), 0, 10) is None


def test_keyword_hover_is_unchanged(fake_stdlib):
    value = _hover_value("let q = fn(1)", 10)
    assert "Define a function." in value


def test_unparseable_file_does_not_break_the_index(fake_stdlib):
    index = stdlib_index()
    assert "encode" in index
    assert all("\ufffd" not in name for name in index)


def test_index_is_cached(fake_stdlib):
    first = stdlib_index()
    second = stdlib_index()
    assert first is second


def test_index_values_are_lists_of_definitions(fake_stdlib):
    index = stdlib_index()
    assert all(isinstance(defs, list) and defs for defs in index.values())
    assert len(index["overloaded"]) == 2


def test_many_definitions_are_capped_and_the_rest_are_named(fake_stdlib):
    path = fake_stdlib / "more.ltl"
    path.write_text(
        "\n".join(
            f"/// Definition {i}.\nfn many(a: int) -> int {{" for i in range(5)
        ),
        encoding="utf-8",
    )
    stdlib_index.cache_clear()
    value = _hover_value("let m = many(1)", 10)
    assert value.count("fn many(a: int) -> int") == 3
    assert "2 more definition(s)" in value
    assert "stdlib/more.ltl" in value
