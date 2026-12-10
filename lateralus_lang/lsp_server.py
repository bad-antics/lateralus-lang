import json
import os
import sys
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote

# ----------------------------------------------------------------------
# Position Encoding Helpers (LSP UTF-16 support)
# ----------------------------------------------------------------------

def utf16_index_to_python_index(line_text: str, utf16_character: int) -> int:
    """Convert an LSP UTF-16 character offset to a Python string index."""
    current_utf16 = 0
    for idx, char in enumerate(line_text):
        if current_utf16 >= utf16_character:
            return idx
        # Characters outside the BMP take 2 UTF-16 code units (surrogate pairs)
        if ord(char) > 0xFFFF:
            current_utf16 += 2
        else:
            current_utf16 += 1
    return len(line_text)


# ----------------------------------------------------------------------
# TextDocument
# ----------------------------------------------------------------------

class TextDocument:
    def __init__(self, uri: str, text: str):
        self.uri = uri
        self.text = text
        self.lines = text.splitlines(keepends=True)

    def update(self, text: str):
        self.text = text
        self.lines = text.splitlines(keepends=True)

    def get_word_at(self, line: int, utf16_character: int) -> str:
        if line < 0 or line >= len(self.lines):
            return ""
        line_str = self.lines[line]
        # Remove trailing newline characters for word lookup
        clean_line = line_str.rstrip("\r\n")
        
        char_idx = utf16_index_to_python_index(clean_line, utf16_character)
        if char_idx > len(clean_line):
            char_idx = len(clean_line)

        # If char_idx points right after a word or inside a word, find word boundaries
        start = char_idx
        while start > 0 and (clean_line[start - 1].isalnum() or clean_line[start - 1] == "_"):
            start -= 1

        end = char_idx
        while end < len(clean_line) and (clean_line[end].isalnum() or clean_line[end] == "_"):
            end += 1

        if start == end:
            # Maybe we clicked right next to a word
            if char_idx < len(clean_line) and (clean_line[char_idx].isalnum() or clean_line[char_idx] == "_"):
                pass
            elif char_idx > 0 and (clean_line[char_idx - 1].isalnum() or clean_line[char_idx - 1] == "_"):
                end = char_idx
                start = end
                while start > 0 and (clean_line[start - 1].isalnum() or clean_line[start - 1] == "_"):
                    start -= 1
                return clean_line[start:end]
            return ""

        return clean_line[start:end]


# ----------------------------------------------------------------------
# LSP Server Handlers
# ----------------------------------------------------------------------

def handle_definition(server_state, params):
    text_document = params.get("textDocument", {})
    uri = text_document.get("uri")
    position = params.get("position", {})
    line = position.get("line", 0)
    utf16_character = position.get("character", 0)

    doc = server_state.documents.get(uri)
    if not doc:
        return None

    word = doc.get_word_at(line, utf16_character)
    if not word:
        return None

    definition_location = server_state.get_definition(uri, word)
    if not definition_location:
        return None

    return {
        "uri": definition_location.uri,
        "range": {
            "start": {"line": definition_location.start_line, "character": definition_location.start_character},
            "end": {"line": definition_location.end_line, "character": definition_location.end_character}
        }
    }