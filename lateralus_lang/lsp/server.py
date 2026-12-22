"""Lateralus Language Server Protocol (LSP) server implementation."""

from typing import Any, Dict, List, Optional
import re


class LateralusLSPServer:
    """LSP Server for the Lateralus programming language."""

    def __init__(self) -> None:
        self.documents: Dict[str, str] = {}
        self.symbols: Dict[str, Dict[str, Any]] = {}

    def did_open(self, uri: str, text: str) -> None:
        """Handle textDocument/didOpen."""
        self.documents[uri] = text
        self._parse_symbols(uri, text)

    def did_change(self, uri: str, text: str) -> None:
        """Handle textDocument/didChange."""
        self.documents[uri] = text
        self._parse_symbols(uri, text)

    def _parse_symbols(self, uri: str, text: str) -> None:
        """Parse function definitions, types, and doc comments from source code."""
        lines = text.splitlines()
        current_docs: List[str] = []

        for line_idx, line in enumerate(lines):
            stripped = line.strip()
            # Match documentation comments (---)
            if stripped.startswith("---"):
                doc_text = stripped.lstrip("-").strip()
                current_docs.append(doc_text)
                continue

            # Match function definitions: fn name<generics>(params) return_type
            fn_match = re.match(r"^fn\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*(\([^)]*\))(?:\s*->\s*([^{]+))?", stripped)
            if fn_match:
                name = fn_match.group(1)
                params = fn_match.group(2)
                ret_type = fn_match.group(3).strip() if fn_match.group(3) else "()"
                
                signature = f"fn {name}{params} -> {ret_type}"
                doc_str = "\n".join(current_docs) if current_docs else "No documentation available."

                self.symbols[name] = {
                    "kind": "function",
                    "signature": signature,
                    "documentation": doc_str,
                    "line": line_idx,
                }
                current_docs = []
            else:
                if not stripped.startswith("--"):
                    current_docs = []

    def hover(self, uri: str, line: int, character: int) -> Optional[Dict[str, Any]]:
        """Handle textDocument/hover requests to show signature and docstrings."""
        text = self.documents.get(uri)
        if not text:
            return None

        lines = text.splitlines()
        if line < 0 or line >= len(lines):
            return None

        current_line = lines[line]
        
        # Extract word identifier at cursor position
        word_match = re.finditer(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", current_line)
        target_word = None
        for match in word_match:
            start, end = match.span()
            if start <= character <= end:
                target_word = match.group(0)
                break

        if not target_word or target_word not in self.symbols:
            return None

        sym = self.symbols[target_word]
        content = f"```lateralus\n{sym['signature']}\n```\n\n{sym['documentation']}"

        return {
            "contents": {
                "kind": "markdown",
                "value": content
            }
        }