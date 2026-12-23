# -*- coding: utf-8 -*-
"""
Lateralus Lexer
---------------
Hand-written lexer for the Lateralus language.
"""

from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Optional, Tuple, Any


class TokenType(Enum):
    # Keywords
    LET = auto()
    MUT = auto()
    CONST = auto()
    FN = auto()
    STRUCT = auto()
    ENUM = auto()
    TRAIT = auto()
    IMPL = auto()
    IF = auto()
    ELSE = auto()
    MATCH = auto()
    FOR = auto()
    IN = auto()
    WHILE = auto()
    RETURN = auto()
    IMPORT = auto()
    FROM = auto()
    PUB = auto()
    MODULE = auto()
    ASYNC = auto()
    AWAIT = auto()
    TRUE = auto()
    FALSE = auto()
    AS = auto()
    TYPE = auto()
    WHERE = auto()
    GUARD = auto()

    # Identifiers and Literals
    IDENT = auto()
    INT = auto()
    FLOAT = auto()
    STRING = auto()

    # Operators and Punctuation
    PLUS = auto()         # +
    MINUS = auto()        # -
    STAR = auto()         # *
    SLASH = auto()        # /
    PERCENT = auto()      # %
    EQ = auto()           # =
    EQEQ = auto()         # ==
    NEQ = auto()          # !=
    LT = auto()           # <
    LTE = auto()          # <=
    GT = auto()           # >
    GTE = auto()          # >=
    ARROW = auto()        # =>
    FAT_ARROW = auto()    # => (alias or distinct)
    THIN_ARROW = auto()   # ->
    PIPE = auto()         # |
    PIPE_GT = auto()      # |>
    PIPE_Q_GT = auto()    # |?>
    PIPE_GT_GT = auto()   # |>>
    PIPE_GT_PIPE = auto() # |>|
    DOT = auto()          # .
    DOTDOT = auto()       # ..
    COMMA = auto()        # ,
    COLON = auto()        # :
    SEMICOLON = auto()    # ;
    LPAREN = auto()       # (
    RPAREN = auto()       # )
    LBRACE = auto()       # {
    RBRACE = auto()       # }
    LBRACKET = auto()     # [
    RBRACKET = auto()     # ]
    AMP = auto()          # &
    AMPAMP = auto()       # &&
    BARBAR = auto()       # ||
    BANG = auto()         # !
    QUESTION = auto()     # ?
    UNDERSCORE = auto()   # _

    # Special
    EOF = auto()
    ERROR = auto()


@dataclass
class Token:
    type: TokenType
    lexeme: str
    line: int
    col: int
    literal: Any = None

    def __repr__(self):
        return f"Token({self.type.name}, {repr(self.lexeme)}, line={self.line}, col={self.col})"


KEYWORDS = {
    "let": TokenType.LET,
    "mut": TokenType.MUT,
    "const": TokenType.CONST,
    "fn": TokenType.FN,
    "struct": TokenType.STRUCT,
    "enum": TokenType.ENUM,
    "trait": TokenType.TRAIT,
    "impl": TokenType.IMPL,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "match": TokenType.MATCH,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "while": TokenType.WHILE,
    "return": TokenType.RETURN,
    "import": TokenType.IMPORT,
    "from": TokenType.FROM,
    "pub": TokenType.PUB,
    "module": TokenType.MODULE,
    "async": TokenType.ASYNC,
    "await": TokenType.AWAIT,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "as": TokenType.AS,
    "type": TokenType.TYPE,
    "where": TokenType.WHERE,
    "guard": TokenType.GUARD,
}


class LexerError(Exception):
    def __init__(self, message: str, line: int, col: int):
        super().__init__(f"{message} at line {line}, col {col}")
        self.line = line
        self.col = col


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.tokens: List[Token] = []
        self.start = 0
        self.current = 0
        self.line = 1
        self.col = 1

    def lex(self) -> List[Token]:
        while not self._is_at_end():
            self.start = self.current
            self._scan_token()

        self.tokens.append(Token(TokenType.EOF, "", self.line, self.col))
        return self.tokens

    def _is_at_end(self) -> bool:
        return self.current >= len(self.source)

    def _advance(self) -> str:
        if self._is_at_end():
            return '\0'
        char = self.source[self.current]
        self.current += 1
        if char == '\n':
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return char

    def _peek(self) -> str:
        if self._is_at_end():
            return '\0'
        return self.source[self.current]

    def _peek_next(self) -> str:
        if self.current + 1 >= len(self.source):
            return '\0'
        return self.source[self.current + 1]

    def _match(self, expected: str) -> bool:
        if self._is_at_end():
            return False
        if self.source[self.current] != expected:
            return False
        self._advance()
        return True

    def _scan_token(self):
        c = self._advance()
        
        # Whitespace
        if c in ' \r\t':
            return
        if c == '\n':
            return

        # Comments and divisions
        if c == '/':
            if self._match('/'):
                self._skip_line_comment()
            elif self._match('*'):
                self._skip_block_comment()
            elif self._match('='):
                # /= or similar if needed, but standard is just slash
                self.tokens.append(Token(TokenType.SLASH, "/", self.line, self.col - 1))
            else:
                self.tokens.append(Token(TokenType.SLASH, "/", self.line, self.col - 1))
        elif c == '#':
            self._skip_line_comment()

        # Single-character tokens
        elif c == '+': self.tokens.append(Token(TokenType.PLUS, "+", self.line, self.col - 1))
        elif c == '-':
            if self._match('>'):
                self.tokens.append(Token(TokenType.THIN_ARROW, "->", self.line, self.col - 2))
            else:
                self.tokens.append(Token(TokenType.MINUS, "-", self.line, self.col - 1))
        elif c == '*': self.tokens.append(Token(TokenType.STAR, "*", self.line, self.col - 1))
        elif c == '%': self.tokens.append(Token(TokenType.PERCENT, "%", self.line, self.col - 1))
        elif c == '(': self.tokens.append(Token(TokenType.LPAREN, "(", self.line, self.col - 1))
        elif c == ')': self.tokens.append(Token(TokenType.RPAREN, ")", self.line, self.col - 1))
        elif c == '{': self.tokens.append(Token(TokenType.LBRACE, "{", self.line, self.col - 1))
        elif c == '}': self.tokens.append(Token(TokenType.RBRACE, "}", self.line, self.col - 1))
        elif c == '[': self.tokens.append(Token(TokenType.LBRACKET, "[", self.line, self.col - 1))
        elif c == ']': self.tokens.append(Token(TokenType.RBRACKET, "]", self.line, self.col - 1))
        elif c == ',': self.tokens.append(Token(TokenType.COMMA, ",", self.line, self.col - 1))
        elif c == ';': self.tokens.append(Token(TokenType.SEMICOLON, ";", self.line, self.col - 1))
        elif c == '?': self.tokens.append(Token(TokenType.QUESTION, "?", self.line, self.col - 1))
        elif c == '_':
            if not self._is_alpha_numeric(self._peek()):
                self.tokens.append(Token(TokenType.UNDERSCORE, "_", self.line, self.col - 1))
            else:
                self._identifier()

        # Operators with potential multi-character forms
        elif c == '=':
            if self._match('='):
                self.tokens.append(Token(TokenType.EQEQ, "==", self.line, self.col - 2))
            elif self._match('>'):
                self.tokens.append(Token(TokenType.FAT_ARROW, "=>", self.line, self.col - 2))
            else:
                self.tokens.append(Token(TokenType.EQ, "=", self.line, self.col - 1))
        elif c == '!':
            if self._match('='):
                self.tokens.append(Token(TokenType.NEQ, "!=", self.line, self.col - 2))
            else:
                self.tokens.append(Token(TokenType.BANG, "!", self.line, self.col - 1))
        elif c == '<':
            if self._match('='):
                self.tokens.append(Token(TokenType.LTE, "<=", self.line, self.col - 2))
            else:
                self.tokens.append(Token(TokenType.LT, "<", self.line, self.col - 1))
        elif c == '>':
            if self._match('='):
                self.tokens.append(Token(TokenType.GTE, ">=", self.line, self.col - 2))
            else:
                self.tokens.append(Token(TokenType.GT, ">", self.line, self.col - 1))
        elif c == '&':
            if self._match('&'):
                self.tokens.append(Token(TokenType.AMPAMP, "&&", self.line, self.col - 2))
            else:
                self.tokens.append(Token(TokenType.AMP, "&", self.line, self.col - 1))
        elif c == '|':
            if self._match('>'):
                if self._match('>'):
                    self.tokens.append(Token(TokenType.PIPE_GT_GT, "|>>", self.line, self.col - 3))
                elif self._match('|'):
                    self.tokens.append(Token(TokenType.PIPE_GT_PIPE, "|>|", self.line, self.col - 3))
                else:
                    self.tokens.append(Token(TokenType.PIPE_GT, "|>", self.line, self.col - 2))
            elif self._match('?'):
                if self._match('>'):
                    self.tokens.append(Token(TokenType.PIPE_Q_GT, "|?>", self.line, self.col - 3))
                else:
                    # Just |?
                    self.tokens.append(Token(TokenType.PIPE, "|", self.line, self.col - 2))
            elif self._match('|'):
                self.tokens.append(Token(TokenType.BARBAR, "||", self.line, self.col - 2))
            else:
                self.tokens.append(Token(TokenType.PIPE, "|", self.line, self.col - 1))
        elif c == '.':
            if self._match('.'):
                self.tokens.append(Token(TokenType.DOTDOT, "..", self.line, self.col - 2))
            else:
                self.tokens.append(Token(TokenType.DOT, ".", self.line, self.col - 1))

        # Literals
        elif c == '"':
            self._string()
        elif self._is_digit(c):
            self._number()

        # Identifiers
        elif self._is_alpha(c):
            self._identifier()

        else:
            raise LexerError(f"Unexpected character: {repr(c)}", self.line, self.col - 1)

    def _skip_line_comment(self):
        while peek_char := self._peek():
            if peek_char == '\n' or peek_char == '\0':
                break
            self._advance()

    def _skip_block_comment(self):
        depth = 1
        while depth > 0 and not self._is_at_end():
            if self._peek() == '/' and self._peek_next() == '*':
                self._advance()
                self._advance()
                depth += 1
            elif self._peek() == '*' and self._peek_next() == '/':
                self._advance()
                self._advance()
                depth -= 1
            else:
                self._advance()

    def _string(self):
        start_line = self.line
        start_col = self.col - 1
        while self._peek() != '"' and not self._is_at_end():
            self._advance()

        if self._is_at_end():
            raise LexerError("Unterminated string", start_line, start_col)

        # The closing quote
        self._advance()
        value = self.source[self.start + 1:self.current - 1]
        self.tokens.append(Token(TokenType.STRING, value, start_line, start_col, literal=value))

    def _number(self):
        start_col = self.col - 1
        while self._is_digit(self._peek()):
            self._advance()

        # Look for fractional part
        is_float = False
        if self._peek() == '.' and self._is_digit(self._peek_next()):
            is_float = True
            self._advance()  # Consume the '.'
            while self._is_digit(self._peek()):
                self._advance()

        lexeme = self.source[self.start:self.current]
        if is_float:
            self.tokens.append(Token(TokenType.FLOAT, lexeme, self.line, start_col, literal=float(lexeme)))
        else:
            self.tokens.append(Token(TokenType.INT, lexeme, self.line, start_col, literal=int(lexeme)))

    def _identifier(self):
        start_col = self.col - 1
        while self._is_alpha_numeric(self._peek()):
            self._advance()

        text = self.source[self.start:self.current]
        token_type = KEYWORDS.get(text, TokenType.IDENT)
        self.tokens.append(Token(token_type, text, self.line, start_col))

    def _is_alpha(self, c: str) -> bool:
        return ('a' <= c <= 'z') or ('A' <= c <= 'Z') or c == '_'

    def _is_digit(self, c: str) -> bool:
        return '0' <= c <= '9'

    def _is_alpha_numeric(self, c: str) -> bool:
        return self._is_alpha(c) or self._is_digit(c)


def lex(source: str) -> List[Token]:
    lexer = Lexer(source)
    return lexer.lex()