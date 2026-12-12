"""
lateralus_lang/parser.py  -  LATERALUS Language Recursive-Descent Parser
===========================================================================
Converts the token stream produced by lexer.py into a full AST.

Grammar overview (simplified EBNF)
------------------------------------
  program        = module_decl? import* stmt*
  stmt           = fn_decl | let_decl | if_stmt | match_stmt
                 | while_stmt | loop_stmt | for_stmt
                 | try_stmt | return_stmt | break | continue
                 | assign_or_expr_stmt
  fn_decl        = pub? async? "fn" IDENT "(" params ")" ("->" type)? block
  let_decl       = "let" mut? IDENT (":" type)? ("=" expr)? ";"
  if_stmt        = "if" expr block ("elif" expr block)* ("else" block)?
  match_stmt     = "match" expr "{" match_arm* "}"
  try_stmt       = "try" block recover* ensure?
  recover        = "recover" (IDENT "(" IDENT ")" | "*" "(" IDENT ")") block
  ensure         = "ensure" block
  expr           = pipeline
  pipeline       = logical ("|>" logical)*
  logical        = comparison (("&&"|"||") comparison)*
  comparison     = bitwise (("=="|"!="|"<"|">"|"<="|">=") bitwise)*
  bitwise        = shift  (("&"|"|"|"^") shift)*
  shift          = additive (("<<"|">>") additive)*
  additive       = multiplicative (("+"|"-") multiplicative)*
  multiplicative = power (("*"|"/"|"%") power)*
  power          = unary ("**" unary)*
  unary          = ("!"|"-"|"~"|typeof|sizeof) unary | postfix
  postfix        = primary ("(" args ")" | "[" expr "]" | "." IDENT | await)*
  primary        = INT | FLOAT | STRING | BOOL | NIL | IDENT
                 | "(" expr ")" | "[" (expr ",")* "]" | "{" map_pairs "}"
                 | fn_lambda | "await" expr | "(" expr "as" type ")"
===========================================================================
"""
from __future__ import annotations

from typing import List, Optional

from .ast_nodes import (
    # v1.6 — low-level / OS-dev constructs
    AddrOfExpr,
    AlignofExpr,
    AssignStmt,
    # v1.6 — concurrency constructs
    AsyncForStmt,
    AwaitExpr,
    # v1.5 — type pattern matching, ADT constructors
    BindingPattern,
    BinOp,
    BlockStmt,
    BreakStmt,
    CallExpr,
    CancelExpr,
    CastExpr,
    # v1.7 — conditional compilation
    CfgExpr,
    ChannelExpr,
    ComprehensionExpr,
    # v1.8 — metaprogramming
    CompTimeBlock,
    ConstFnDecl,
    ContinueStmt,
    Decorator,
    DerefExpr,
    EmitStmt,
    EnumDecl,
    EnumVariant,
    EnumVariantPattern,
    # Base types
    Expr,
    ExprStmt,
    ExternDecl,
    FieldExpr,
    FnDecl,
    ForeignBlock,
    ForeignParam,
    ForStmt,
    GuardExpr,
    Ident,
    IfStmt,
    ImplBlock,
    ImportStmt,
    IndexExpr,
    InlineAsm,
    InterfaceDecl,
    InterpolatedStr,
    LambdaExpr,
    LetDecl,
    ListExpr,
    ListPattern,
    Literal,
    LiteralPattern,
    LoopStmt,
    MacroDecl,
    MacroInvocation,
    MapExpr,
    MatchArm,
    MatchStmt,
    MeasureBlo
)
from .lexer import TokenType, Token, Lexer

class Parser:
    def __init__(self, tokens: List[Token], filename: str = "<unknown>"):
        self.tokens = tokens
        self.filename = filename
        self.pos = 0

    def peek(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return Token(TokenType.EOF, "", 0, 0)

    def advance(self) -> Token:
        tok = self.peek()
        if self.pos < len(self.tokens):
            self.pos += 1
        return tok

    def match(self, token_type: TokenType) -> bool:
        if self.peek().type == token_type:
            self.advance()
            return True
        return False

    def expect(self, token_type: TokenType, msg: str = "") -> Token:
        tok = self.peek()
        if tok.type != token_type:
            raise SyntaxError(f"{self.filename}:{tok.line}:{tok.col}: Expected {token_type.name}, got {tok.type.name} ({msg})")
        return self.advance()

    def parse_program(self) -> Program:
        module_name = None
        imports = []
        body = []

        if self.match(TokenType.MODULE):
            mod_tok = self.expect(TokenType.IDENT, "expected module name")
            module_name = mod_tok.value
            self.match(TokenType.SEMICOLON)

        while self.peek().type == TokenType.IMPORT:
            imports.append(self.parse_import())

        while self.peek().type != TokenType.EOF:
            body.append(self.parse_item())

        return Program(module=module_name, imports=imports, body=body)

    def parse_import(self) -> ImportStmt:
        self.expect(TokenType.IMPORT)
        parts = [self.expect(TokenType.IDENT, "expected import path").value]
        while self.match(TokenType.DOT):
            parts.append(self.expect(TokenType.IDENT, "expected import path segment").value)
        path = ".".join(parts)

        alias = None
        if self.match(TokenType.AS):
            alias = self.expect(TokenType.IDENT, "expected import alias").value

        self.match(TokenType.SEMICOLON)
        return ImportStmt(path=path, alias=alias)

    def parse_item(self) -> Expr:
        tok = self.peek()
        if tok.type == TokenType.FN or (tok.type == TokenType.PUB and self.lookahead_is_fn()):
            return self.parse_fn_decl()
        elif tok.type == TokenType.LET or tok.type == TokenType.CONST:
            return self.parse_let_decl()
        elif tok.type == TokenType.IF:
            return self.parse_if_stmt()
        else:
            # Fallback or general expression statement
            expr = self.parse_expr()
            self.match(TokenType.SEMICOLON)
            return ExprStmt(expr)

    def lookahead_is_fn(self) -> bool:
        # Simple check for pub fn
        if self.pos + 1 < len(self.tokens) and self.tokens[self.pos + 1].type == TokenType.FN:
            return True
        if self.pos + 2 < len(self.tokens) and self.tokens[self.pos + 1].type == TokenType.ASYNC and self.tokens[self.pos + 2].type == TokenType.FN:
            return True
        return False

    def parse_fn_decl(self) -> FnDecl:
        is_pub = self.match(TokenType.PUB)
        is_async = self.match(TokenType.ASYNC)
        self.expect(TokenType.FN)
        name_tok = self.expect(TokenType.IDENT, "expected function name")
        self.expect(TokenType.LPAREN)
        params = []
        # parse params...
        self.expect(TokenType.RPAREN)
        ret_type = None
        if self.match(TokenType.ARROW):
            ret_type = Ident(self.expect(TokenType.IDENT, "expected return type").value)
        body = self.parse_block()
        return FnDecl(name=name_tok.value, params=params, ret_type=ret_type, body=body, is_async=is_async, is_pub=is_pub)

    def parse_let_decl(self) -> LetDecl:
        is_const = self.match(TokenType.CONST)
        if not is_const:
            self.expect(TokenType.LET)
        is_mut = self.match(TokenType.MUT)
        name_tok = self.expect(TokenType.IDENT, "expected variable name")
        type_ = None
        if self.match(TokenType.COLON):
            type_ = Ident(self.expect(TokenType.IDENT, "expected type name").value)
        value = None
        if self.match(TokenType.ASSIGN):
            value = self.parse_expr()
        self.match(TokenType.SEMICOLON)
        return LetDecl(name=name_tok.value, type_=type_, value=value, is_const=is_const, is_mut=is_mut)

    def parse_if_stmt(self) -> IfStmt:
        self.expect(TokenType.IF)
        cond = self.parse_expr()
        then_block = self.parse_block()
        elif_arms = []
        while self.match(TokenType.ELIF) or (self.match(TokenType.ELSE) and self.match(TokenType.IF)):
            elif_cond = self.parse_expr()
            elif_block = self.parse_block()
            elif_arms.append((elif_cond, elif_block))
        else_block = None
        if self.match(TokenType.ELSE):
            else_block = self.parse_block()
        return IfStmt(condition=cond, then_block=then_block, elif_arms=elif_arms, else_block=else_block)

    def parse_block(self) -> BlockStmt:
        self.expect(TokenType.LBRACE)
        stmts = []
        while not self.match(TokenType.RBRACE) and self.peek().type != TokenType.EOF:
            stmts.append(self.parse_item())
        return BlockStmt(stmts=stmts)

    def parse_expr(self) -> Expr:
        tok = self.peek()
        if tok.type == TokenType.INT:
            self.advance()
            return Literal(int(tok.value))
        elif tok.type == TokenType.FLOAT:
            self.advance()
            return Literal(float(tok.value))
        elif tok.type == TokenType.STRING:
            self.advance()
            return Literal(tok.value)
        elif tok.type == TokenType.IDENT:
            self.advance()
            return Ident(tok.value)
        self.advance()
        return Literal(None)

def parse(src: str, filename: str = "<unknown>") -> Program:
    lexer = Lexer(src)
    tokens = lexer.tokenize()
    parser = Parser(tokens, filename)
    return parser.parse_program()