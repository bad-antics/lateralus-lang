"""
Lexer for the Lateralus programming language.
"""

import sys
from typing import List, Tuple, Optional, Any

class LexError(Exception):
    """Exception raised for lexical errors during tokenization."""
    def __init__(self, message: str, filename: str, line: int, column: int):
        super().__init__(f"{filename}:{line}:{column}: {message}")
        self.message = message
        self.filename = filename
        self.line = line
        self.column = column


class Token:
    """Represents a lexical token."""
    def __init__(self, type_: str, value: Any, line: int, column: int, filename: str = "<stdin>"):
        self.type = type_
        self.value = value
        self.line = line
        self.column = column
        self.filename = filename

    def __repr__(self) -> str:
        return f"Token({self.type!r}, {self.value!r}, line={self.line}, col={self.column})"


class Lexer:
    """Lexer for Lateralus."""
    def __init__(self, source: str, filename: str = "<stdin>"):
        self.source = source
        self.filename = filename
        self.pos = 0
        self.line = 1
        self.col = 1
        self.length = len(source)

    def _peek(self, offset: int = 0) -> str:
        p = self.pos + offset
        if p >= self.length:
            return "\0"
        return self.source[p]

    def _advance(self) -> str:
        ch = self._peek()
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def _read_number(self, start_line: int, start_col: int) -> Token:
        start_pos = self.pos - 1
        has_dot = False
        has_exp = False
        is_hex = False
        is_bin = False

        ch = self._peek()
        if self.source[start_pos] == '0' and (ch == 'x' or ch ==