# -*- coding: utf-8 -*-
"""
Lateralus Language Server Protocol (LSP) Implementation.
Provides IDE support (completion, diagnostics, hover, definition, rename, formatting).
"""

import re
import os
import sys
import json
import logging
from typing import Dict, List, Any, Optional, Tuple

logger = logging.getLogger("lateralus.lsp")


def _to_utf16_offset(s: str, char_index: int) -> int:
    """Convert a Python string character index to a UTF-16 code unit offset."""
    if char_index <= 0:
        return 0
    if char_index >= len(s):
        s_enc = s.encode("utf-16-le")
        return len(s_enc) // 2
    sub = s[:char_index]
    return len(sub.encode("utf-16-le")) // 2


def _from_utf16_offset(s: str, utf16_offset: int) -> int:
    """Convert a UTF-16 code unit offset back to a Python string character index."""
    if utf16_offset <= 0:
        return 0
    encoded = s.encode("utf-16-le")
    target_bytes = utf16_offset * 2
    if target_bytes >= len(encoded):
        return len(s)
    # Decode back up to utf16_offset code units
        try:
            sub_decoded = encoded[:target_bytes].decode("utf-16-le")
            return len(sub_decoded)
        except UnicodeDecodeError:
            # If we split in the middle of a surrogate pair, adjust by 2 bytes
            sub_decoded = encoded[:target_bytes - 2].decode("utf-16-le", errors="ignore")
            return len(sub_decoded)


class DocumentStore:
    """Manages open documents in the LSP server."""

    def __init__(self):
        self._docs: Dict[str, Dict[str, Any]] = {}

    def open(self, uri: str, language_id: str, text: str, version: int = 1):
        self._docs[uri] = {
            "languageId": language_id,
            "text": text,
            "version": version,
            "lines": text.splitlines(keepends=False)
        }

    def update(self, uri: str, text: str, version: int = 1):
        if uri in self._docs:
            self._docs[uri]["text"] = text
            self._docs[uri]["version"] = version
            self._docs[uri]["lines"] = text.splitlines(keepends=False)

    def close(self, uri: str):
        if uri in self._docs:
            del self._docs[uri]

    def get_text(self, uri: str) -> Optional[str]:
        doc = self._docs.get(uri)
        return doc["text"] if doc else None

    def get_lines(self, uri: str) -> Optional[List[str]]:
        doc = self._docs.get(uri)
        return doc["lines"] if doc else None


class LateralusLSP:
    """Main LSP Server class for Lateralus."""

    def __init__(self):
        self.documents = DocumentStore()

    def handle_rename(self, msg_id: int, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle textDocument/rename request with correct UTF-16 code unit offsets."""
        text_document = params.get("textDocument", {})
        uri = text_document.get("uri")
        position = params.get("position", {})
        line_idx = position.get("line", 0)
        char_idx = position.get("character", 0)
        new_name = params.get("newName", "")

        lines = self.documents.get_lines(uri)
        if lines is None or line_idx >= len(lines):
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"changes": {}}}

        target_line = lines[line_idx]
        py_char_idx = _from_utf16_offset(target_line, char_idx)

        # Find word at position
        word_match = re.search(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', target_line)
        old_name = None
        for m in re.finditer(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', target_line):
            if m.start() <= py_char_idx <= m.end():
                old_name = m.group(0)
                break

        if not old_name:
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"changes": {}}}

        changes: List[Dict[str, Any]] = []
        for idx, line in enumerate(lines):
            for m in re.finditer(r'\b' + re.escape(old_name) + r'\b', line):
                start_py = m.start()
                end_py = m.end()
                start_utf16 = _to_utf16_offset(line, start_py)
                end_utf16 = _to_utf16_offset(line, end_py)
                changes.append({
                    "range": {
                        "start": {"line": idx, "character": start_utf16},
                        "end": {"line": idx, "character": end_utf16}
                    },
                    "newText": new_name
                })

        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "changes": {
                    uri: changes
                }
            }
        }