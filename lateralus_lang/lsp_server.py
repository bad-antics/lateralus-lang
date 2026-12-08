"""Language Server Protocol (LSP) server for Lateralus."""

import re
from typing import Any, Dict, List, Optional


class TextDocument:
    """Represents an open text document in the LSP server."""

    def __init__(self, uri: str, language_id: str, version: int, text: str):
        self.uri = uri
        self.language_id = language_id
        self.version = version
        self.text = text
        self.lines = text.splitlines(keepends=True)


def get_word_at(doc: TextDocument, line: int, character: int) -> str:
    """Extracts the word/identifier at the given position."""
    if line < 0 or line >= len(doc.lines):
        return ""
    line_text = doc.lines[line]
    if character < 0 or character > len(line_text):
        return ""

    # Find start of word
    start = character
    while start > 0 and (line_text[start - 1].isalnum() or line_text[start - 1] == "_"):
        start -= 1

    # Find end of word
    end = character
    while end < len(line_text) and (line_text[end].isalnum() or line_text[end] == "_"):
        end += 1

    return line_text[start:end]


def get_prefix_at(doc: TextDocument, line: int, character: int) -> str:
    """Extracts the identifier prefix immediately preceding the given cursor position."""
    if line < 0 or line >= len(doc.lines):
        return ""
    line_text = doc.lines[line]
    if character < 0:
        return ""
    if character > len(line_text):
        character = len(line_text)

    start = character
    while start > 0 and (line_text[start - 1].isalnum() or line_text[start - 1] == "_"):
        start -= 1

    return line_text[start:character]


# Standard library completions for Lateralus
STD_COMPLETIONS = [
    {"label": "print", "kind": 3, "detail": "fn print(val: any) -> void"},
    {"label": "println", "kind": 3, "detail": "fn println(val: any) -> void"},
    {"label": "len", "kind": 3, "detail": "fn len(collection: any) -> int"},
    {"label": "range", "kind": 3, "detail": "fn range(start: int, end: int) -> list[int]"},
    {"label": "map", "kind": 3, "detail": "fn map(f: fn, list: list) -> list"},
    {"label": "filter", "kind": 3, "detail": "fn filter(f: fn, list: list) -> list"},
    {"label": "reduce", "kind": 3, "detail": "fn reduce(f: fn, init: any, list: list) -> any"},
    {"label": "assert", "kind": 3, "detail": "fn assert(cond: bool) -> void"},
    {"label": "panic", "kind": 3, "detail": "fn panic(msg: string) -> void"},
    {"label": "type_of", "kind": 3, "detail": "fn type_of(val: any) -> string"},
]


def get_completions(doc: TextDocument, line: int, character: int) -> List[Dict[str, Any]]:
    """Returns completion items for the given document position."""
    prefix = get_prefix_at(doc, line, character)
    
    # Filter standard completions by prefix
    completions = []
    for item in STD_COMPLETIONS:
        if not prefix or item["label"].startswith(prefix):
            completions.append(item)

    return completions