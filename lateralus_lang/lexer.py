# -*- coding: utf-8 -*-
"""
Lateralus Lexer
Transforms Lateralus source code into a stream of Tokens.
"""

import sys
from typing import List, Optional, Tuple, Any

# Token Types
IDENT = "IDENT"
INT = "INT"
FLOAT = "FLOAT"
STRING = "STRING"
CHAR = "CHAR"
BOOL = "BOOL"
KEYWORD = "KEYWORD"
SYMBOL = "SYMBOL"
COMMENT = "COMMENT"
EOF = "EOF"

KEYWORDS = {
    "fn", "let", "mut", "if", "else", "match", "struct", "enum", "type",
    "trait", "impl", "pub", "use", "mod", "return", "true", "false",
    "for", "while", "in", "break", "continue", "async", "await", "law"
}

class Token:
    def __init__(self, type_: str, value: Any, line: int, col: int):
        self.type = type_
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return f"Token({self.type}, {repr(self.value)}, {self.line}:{self.col})"

    def __eq__(self, other):
        if not isinstance(other, Token):
            return False
        return (self.type == other.type and 
                self.value == other.value and 
                self.line == other.line and 
                self.col == other.col)

class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1
        self.length = len(source)

    def _cur(self) -> str:
        if self.pos >= self.length:
            return "\0"
        return self.source[self.pos]

    def _peek(self, n: int = 1) -> str:
        p = self.pos + n
        if p >= self.length:
            return "\0"
        return self.source[p]

    def _advance(self) -> str:
        ch = self._cur()
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def tokenize(self) -> List[Token]:
        tokens = []
        while self.pos < self.length:
            ch = self._cur()

            # Whitespace
            if ch.isspace():
                self._advance()
                continue

            # Comments
            if ch == "/" and self._peek() == "/":
                start_line, start_col = self.line, self.col
                comment_val = ""
                while self._cur() != "\n" and self._cur() != "\0":
                    comment_val += self._advance()
                tokens.append(Token(COMMENT, comment_val, start_line, start_col))
                continue

            if ch == "/" and self._peek() == "*":
                start_line, start_col = self.line, self.col
                comment_val = ""
                self._advance() # /
                self._advance() # *
                while self.pos < self.length:
                    if self._cur() == "*" and self._peek() == "/":
                        self._advance()
                        self._advance()
                        break
                    comment_val += self._advance()
                tokens.append(Token(COMMENT, comment_val, start_line, start_col))
                continue

            # Identifiers & Keywords
            if ch.isalpha() or ch == "_":
                start_line, start_col = self.line, self.col
                val = ""
                while self._cur().isalnum() or self._cur() == "_":
                    val += self._advance()
                
                if val in KEYWORDS:
                    tokens.append(Token(KEYWORD, val, start_line, start_col))
                elif val in ("true", "false"):
                    tokens.append(Token(BOOL, val == "true", start_line, start_col))
                else:
                    tokens.append(Token(IDENT, val, start_line, start_col))
                continue

            # Numbers
            if ch.isdigit():
                start_line, start_col = self.line, self.col
                val = ""
                is_float = False
                while self._cur().isdigit() or (self._cur() == "." and self._peek().isdigit() and not is_float):
                    if self._cur() == ".":
                        is_float = True
                    val += self._advance()
                
                if is_float:
                    tokens.append(Token(FLOAT, float(val), start_line, start_col))
                else:
                    tokens.append(Token(INT, int(val), start_line, start_col))
                continue

            # Strings
            if ch == '"':
                tokens.append(self._read_string())
                continue

            # Characters
            if ch == "'":
                start_line, start_col = self.line, self.col
                self._advance() # '
                val = ""
                if self._cur() == "\\":
                    self._advance()
                    escaped = self._advance()
                    if escaped == "n":
                        val = "\n"
                    elif escaped == "t":
                        val = "\t"
                    elif escaped == "\\":
                        val = "\\"
                    elif escaped == "'":
                        val = "'"
                    else:
                        val = escaped
                else:
                    val = self._advance()
                
                if self._cur() == "'":
                    self._advance()
                tokens.append(Token(CHAR, val, start_line, start_col))
                continue

            # Multi-character Operators / Symbols
            if ch == "|" and self._peek() == ">" and self._peek(2) == ">":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "|>>", start_line, start_col))
                continue

            if ch == "|" and self._peek() == "?" and self._peek(2) == ">":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "|?>", start_line, start_col))
                continue

            if ch == "|" and self._peek() == ">" and self._peek(2) == "|":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "|>|", start_line, start_col))
                continue

            if ch == "|" and self._peek() == ">":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "|>", start_line, start_col))
                continue

            if ch == "." and self._peek() == "." and self._peek(2) == ".":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "...", start_line, start_col))
                continue

            if ch == "." and self._peek() == ".":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "..", start_line, start_col))
                continue

            if ch == "=" and self._peek() == "=":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "==", start_line, start_col))
                continue

            if ch == "!" and self._peek() == "=":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "!=", start_line, start_col))
                continue

            if ch == "<" and self._peek() == "=":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "<=", start_line, start_col))
                continue

            if ch == ">" and self._peek() == "=":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance()
                tokens.append(Token(SYMBOL, ">=", start_line, start_col))
                continue

            if ch == "-" and self._peek() == ">":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "->", start_line, start_col))
                continue

            if ch == "=" and self._peek() == ">":
                start_line, start_col = self.line, self.col
                self._advance(); self._advance()
                tokens.append(Token(SYMBOL, "=>", start_line, start_col))
                continue

            # Single-character Symbols
            start_line, start_col = self.line, self.col
            tokens.append(Token(SYMBOL, self._advance(), start_line, start_col))

        tokens.append(Token(EOF, None, self.line, self.col))
        return tokens

    def _read_string(self) -> Token:
        start_line, start_col = self.line, self.col
        self._advance() # opening quote
        
        parts = []
        current_str = ""
        
        while self.pos < self.length:
            ch = self._cur()
            if ch == '"':
                self._advance()
                if current_str or not parts:
                    parts.append(('str', current_str))
                break
            elif ch == "{" and self._peek() == "{":
                self._advance()
                self._advance()
                current_str += "{"
            elif ch == "{":
                self._advance()
                if current_str:
                    parts.append(('str', current_str))
                    current_str = ""
                # Read interpolation expression until matching '}'
                depth = 1
                expr_str = ""
                while self.pos < self.length and depth > 0:
                    c = self._advance()
                    if c == "{":
                        depth += 1
                    elif c == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    expr_str += c
                parts.append(('expr', expr_str))
            elif ch == "\\":
                self._advance()
                escaped = self._advance()
                if escaped == "n":
                    current_str += "\n"
                elif escaped == "t":
                    current_str += "\t"
                elif escaped == '"':
                    current_str += '"'
                elif escaped == "\\":
                    current_str += "\\"
                else:
                    current_str += "\\" + escaped
            else:
                current_str += self._advance()
        
        if len(parts) == 1 and parts[0][0] == 'str':
            return Token(STRING, parts[0][1], start_line, start_col)
        else:
            return Token(STRING, parts, start_line, start_col)

def lex(source: str) -> List[Token]:
    return Lexer(source).tokenize()