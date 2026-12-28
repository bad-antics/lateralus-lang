"""
Lateralus Language Server Protocol (LSP) implementation.
Provides language features including hover signatures, diagnostics, and code intelligence.
"""

import os
import json
import logging
from typing import Dict, Any, Optional, List

logger = logging.getLogger("lateralus.lsp")

class LateralusLSP:
    """Language Server Protocol handler for Lateralus."""

    def __init__(self) -> None:
        self.documents: Dict[str, str] = {}
        self.symbols: Dict[str, Dict[str, Any]] = {
            "println": {"type": "fn(str) -> void", "doc": "Prints a string to stdout with a newline."},
            "len": {"type": "fn(Collection[T]) -> int", "doc": "Returns the length of a collection."},
            "map": {"type": "fn(Collection[T], fn(T) -> U) -> Collection[U]", "doc": "Transforms collection elements via mapper function."},
            "filter": {"type": "fn(Collection[T], fn(T) -> bool) -> Collection[T]", "doc": "Filters collection elements via predicate function."}
        }

    def open_document(self, uri: str, content: str) -> None:
        """Tracks open documents in the workspace."""
        self.documents[uri] = content
        self._index_symbols(content)

    def update_document(self, uri: str, content: str) -> None:
        """Updates document content."""
        self.documents[uri] = content
        self._index_symbols(content)

    def _index_symbols(self, content: str) -> None:
        """Parses document content to extract defined symbols and signatures."""
        for line in content.splitlines():
            line = line.strip()
            if line.startswith("fn "):
                parts = line[3:].split("(", 1)
                if len(parts) >= 2:
                    name = parts[0].strip().split()[0]
                    # Simple heuristic symbol indexing
                    sig = line.split("{")[0].strip()
                    self.symbols[name] = {
                        "type": sig,
                        "doc": f"User-defined function signature: {sig}"
                    }

    def hover(self, uri: str, line: int, character: int) -> Optional[Dict[str, Any]]:
        """
        Handles textDocument/hover requests, returning hover signatures and documentation.
        """
        if uri not in self.documents:
            return None

        content = self.documents[uri]
        lines = content.splitlines()
        if line < 0 or line >= len(lines):
            return None

        target_line = lines[line]
        
        # Extract word under cursor
        words = target_line.strip().split()
        if not words:
            return None

        # Find matching symbol in the line or near character offset
        matched_symbol = None
        for word in words:
            clean_word = "".join(c for c in word if c.isalnum() or c == "_")
            if clean_word in self.symbols:
                matched_symbol = clean_word
                break

        if not matched_symbol:
            return None

        sym_info = self.symbols[matched_symbol]
        signature_md = f"```lateralus\n{sym_info['type']}\n```\n\n{sym_info['doc']}"

        return {
            "contents": {
                "kind": "markdown",
                "value": signature_md
            },
            "range": {
                "start": {"line": line, "character": 0},
                "end": {"line": line, "character": len(target_line)}
            }
        }

    def handle_request(self, request_json: str) -> str:
        """Processes incoming JSON-RPC LSP requests."""
        try:
            req = json.loads(request_json)
            method = req.get("method")
            params = req.get("params", {})

            if method == "textDocument/didOpen":
                doc = params.get("textDocument", {})
                self.open_document(doc.get("uri", ""), doc.get("text", ""))
                return json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "result": None})

            elif method == "textDocument/didChange":
                doc = params.get("textDocument", {})
                changes = params.get("contentChanges", [])
                if changes:
                    self.update_document(doc.get("uri", ""), changes[-1].get("text", ""))
                return json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "result": None})

            elif method == "textDocument/hover":
                text_doc = params.get("textDocument", {})
                position = params.get("position", {})
                uri = text_doc.get("uri", "")
                row = position.get("line", 0)
                col = position.get("character", 0)

                result = self.hover(uri, row, col)
                return json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "result": result})

            else:
                return json.dumps({
                    "jsonrpc": "2.0",
                    "id": req.get("id"),
                    "error": {"code": -32601, "message": f"Method not found: {method}"}
                })
        except Exception as e:
            logger.error("LSP request handling error: %s", e)
            return json.dumps({
                "jsonrpc": "2.0",
                "error": {"code": -32603, "message": str(e)}
            })