# -*- coding: utf-8 -*-
"""
Lateralus Language Parser.
Converts tokens from the lexer into an Abstract Syntax Tree (AST).
"""

from typing import List, Optional, Any, Tuple
from lateralus_lang.lexer import Token, TK
from lateralus_lang.ast_nodes import (
    Program, FnDef, RecordDef, EnumDef, ModuleDef, UseDecl, ImplDef, TraitDef,
    Param, TypeAnnotation, Expr, Pipeline, MatchExpr, Block, LiteralExpr,
    IdentExpr, FnCallExpr, FieldAccessExpr, LambdaExpr, IfExpr, LetStmt,
    ReturnStmt, AssignExpr, BinaryExpr, UnaryExpr, ArrayExpr, MapExpr,
    MatchArm, StructInitExpr, TryExpr, TryCatchExpr, ForStmt, WhileStmt,
    BreakStmt, ContinueStmt, TypeAliasDef, PublicItem, TupleExpr, ImportDecl
)

class ParseError(Exception):
    def __init__(self, message: str, token: Token):
        super().__init__(f"{token.line}:{token.column} ParseError: {message} (got {token.type.name} '{token.value}')")
        self.token = token


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def current(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return self.tokens[-1]  # EOF

    def peek(self, offset: int = 1) -> Token:
        target_pos = self.pos + offset
        if target_pos < len(self.tokens):
            return self.tokens[target_pos]
        return self.tokens[-1]

    def advance(self) -> Token:
        tok = self.current()
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def expect(self, token_type: TK) -> Token:
        tok = self.current()
        if tok.type != token_type:
            raise ParseError(f"expected {token_type.name}", tok)
        return self.advance()

    def match(self, token_type: TK) -> bool:
        if self.current().type == token_type:
            self.advance()
            return True
        return False

    def parse(self) -> Program:
        items = []
        while self.current().type != TK.EOF:
            # Skip stray semicolons at top level if any
            if self.match(TK.SEMICOLON):
                continue
            item = self.parse_item()
            items.append(item)
        return Program(items=items)

    def parse_doc_comment(self) -> Optional[str]:
        if self.current().type == TK.DOC_COMMENT:
            return self.advance().value
        return None

    def parse_item(self) -> Any:
        doc = self.parse_doc_comment()
        is_pub = False
        if self.current().type == TK.KW_PUB:
            self.advance()
            is_pub = True

        tok = self.current()
        if tok.type == TK.KW_FN:
            item = self.parse_fn_def()
        elif tok.type == TK.KW_RECORD:
            item = self.parse_record_def()
        elif tok.type == TK.KW_ENUM:
            item = self.parse_enum_def()
        elif tok.type == TK.KW_MODULE:
            item = self.parse_module_def()
        elif tok.type in (TK.KW_IMPORT, TK.KW_FROM):
            item = self.parse_import_decl()
        elif tok.type == TK.KW_IMPL:
            item = self.parse_impl_def()
        elif tok.type == TK.KW_TRAIT:
            item = self.parse_trait_def()
        elif tok.type == TK.KW_TYPE:
            item = self.parse_type_alias_def()
        else:
            raise ParseError("expected item definition (fn, record, enum, module, import, impl, trait, type)", tok)

        if doc and hasattr(item, 'doc_comment'):
            item.doc_comment = doc
        if is_pub:
            if hasattr(item, 'is_pub'):
                item.is_pub = True
            else:
                item = PublicItem(item=item)
        return item

    def parse_fn_def(self) -> FnDef:
        self.expect(TK.KW_FN)
        name_tok = self.expect(TK.IDENT)
        
        generics = []
        if self.current().type == TK.LT:
            self.advance()
            while True:
                g_tok = self.expect(TK.IDENT)
                generics.append(g_tok.value)
                if self.match(TK.COMMA):
                    continue
                break
            self.expect(TK.GT)

        self.expect(TK.LPAREN)
        params = []
        if self.current().type != TK.RPAREN:
            while True:
                p_doc = self.parse_doc_comment()
                p_name = self.expect(TK.IDENT)
                self.expect(TK.COLON)
                p_type = self.parse_type_annotation()
                params.append(Param(name=p_name.value, type_annot=p_type, doc_comment=p_doc))
                if self.match(TK.COMMA):
                    if self.current().type == TK.RPAREN:
                        break
                    continue
                break
        self.expect(TK.RPAREN)

        return_type = None
        if self.match(TK.ARROW):
            return_type = self.parse_type_annotation()

        body = self.parse_block()
        return FnDef(name=name_tok.value, generics=generics, params=params, return_type=return_type, body=body)

    def parse_type_annotation(self) -> TypeAnnotation:
        tok = self.current()
        if tok.type == TK.IDENT:
            self.advance()
            name = tok.value
            args = []
            if self.current().type == TK.LT:
                self.advance()
                while True:
                    args.append(self.parse_type_annotation())
                    if self.match(TK.COMMA):
                        continue
                    break
                self.expect(TK.GT)
            return TypeAnnotation(name=name, args=args)
        elif tok.type == TK.LPAREN:
            self.advance()
            types = []
            if self.current().type != TK.RPAREN:
                while True:
                    types.append(self.parse_type_annotation())
                    if self.match(TK.COMMA):
                        continue
                    break
            self.expect(TK.RPAREN)
            return TypeAnnotation(name="Tuple", args=types)
        elif tok.type == TK.LBRACKET:
            self.advance()
            elem_type = self.parse_type_annotation()
            self.expect(TK.RBRACKET)
            return TypeAnnotation(name="Array", args=[elem_type])
        else:
            raise ParseError("expected type annotation", tok)

    def parse_record_def(self) -> RecordDef:
        self.expect(TK.KW_RECORD)
        name_tok = self.expect(TK.IDENT)
        
        generics = []
        if self.current().type == TK.LT:
            self.advance()
            while True:
                g_tok = self.expect(TK.IDENT)
                generics.append(g_tok.value)
                if self.match(TK.COMMA):
                    continue
                break
            self.expect(TK.GT)

        self.expect(TK.LBRACE)
        fields = []
        while self.current().type != TK.RBRACE and self.current().type != TK.EOF:
            f_doc = self.parse_doc_comment()
            f_name = self.expect(TK.IDENT)
            self.expect(TK.COLON)
            f_type = self.parse_type_annotation()
            fields.append((f_name.value, f_type, f_doc))
            self.match(TK.COMMA)
        self.expect(TK.RBRACE)
        return RecordDef(name=name_tok.value, generics=generics, fields=fields)

    def parse_enum_def(self) -> EnumDef:
        self.expect(TK.KW_ENUM)
        name_tok = self.expect(TK.IDENT)
        
        generics = []
        if self.current().type == TK.LT:
            self.advance()
            while True:
                g_tok = self.expect(TK.IDENT)
                generics.append(g_tok.value)
                if self.match(TK.COMMA):
                    continue
                break
            self.expect(TK.GT)

        self.expect(TK.LBRACE)
        variants = []
        while self.current().type != TK.RBRACE and self.current().type != TK.EOF:
            v_doc = self.parse_doc_comment()
            v_name = self.expect(TK.IDENT)
            v_types = []
            if self.current().type == TK.LPAREN:
                self.advance()
                if self.current().type != TK.RPAREN:
                    while True:
                        v_types.append(self.parse_type_annotation())
                        if self.match(TK.COMMA):
                            continue
                        break
                self.expect(TK.RPAREN)
            variants.append((v_name.value, v_types, v_doc))
            self.match(TK.COMMA)
        self.expect(TK.RBRACE)
        return EnumDef(name=name_tok.value, generics=generics, variants=variants)

    def parse_module_def(self) -> ModuleDef:
        self.expect(TK.KW_MODULE)
        name_tok = self.expect(TK.IDENT)
        self.expect(TK.LBRACE)
        items = []
        while self.current().type != TK.RBRACE and self.current().type != TK.EOF:
            if self.match(TK.SEMICOLON):
                continue
            items.append(self.parse_item())
        self.expect(TK.RBRACE)
        return ModuleDef(name=name_tok.value, items=items)

    def parse_import_decl(self) -> ImportDecl:
        if self.current().type == TK.KW_IMPORT:
            return self._parse_import()
        elif self.current().type == TK.KW_FROM:
            return self._parse_from_import()
        else:
            raise ParseError("expected import or from", self.current())

    def _parse_import(self) -> ImportDecl:
        self.expect(TK.KW_IMPORT)
        path = []
        while True:
            tok = self.current()
            if tok.type == TK.IDENT:
                path.append(self.advance().value)
            elif tok.type == TK.KW_ASYNC:
                # Allow 'async' keyword in import path segments (e.g. stdlib.async)
                self.advance()
                path.append("async")
            else:
                raise ParseError("expected identifier", tok)
            if self.match(TK.DOT):
                continue
            break
        alias = None
        if self.match(TK.KW_AS):
            alias_tok = self.expect(TK.IDENT)
            alias = alias_tok.value
        return ImportDecl(path=path, alias=alias, names=[])

    def _parse_from_import(self) -> ImportDecl:
        self.expect(TK.KW_FROM)
        path = []
        while True:
            tok = self.current()
            if tok.type == TK.IDENT:
                path.append(self.advance().value)
            elif tok.type == TK.KW_ASYNC:
                self.advance()
                path.append("async")
            else:
                raise ParseError("expected identifier", tok)
            if self.match(TK.DOT):
                # Check if next is import keyword
                if self.current().type == TK.KW_IMPORT:
                    break
                continue
            break
        self.expect(TK.KW_IMPORT)
        names = []
        while True:
            name_tok = self.expect(TK.IDENT)
            alias = None
            if self.match(TK.KW_AS):
                alias_tok = self.expect(TK.IDENT)
                alias = alias_tok.value
            names.append((name_tok.value, alias))
            if self.match(TK.COMMA):
                continue
            break
        return ImportDecl(path=path, alias=None, names=names)

    def parse_impl_def(self) -> ImplDef:
        self.expect(TK.KW_IMPL)
        
        generics = []
        if self.current().type == TK.LT:
            self.advance()
            while True:
                g_tok = self.expect(TK.IDENT)
                generics.append(g_tok.value)
                if self.match(TK.COMMA):
                    continue
                break
            self.expect(TK.GT)

        trait_name = None
        first_type = self.parse_type_annotation()
        
        if self.match(TK.KW_FOR):
            trait_name = first_type
            self_type = self.parse_type_annotation()
        else:
            self_type = first_type

        self.expect(TK.LBRACE)
        methods = []
        while self.current().type != TK.RBRACE and self.current().type != TK.EOF:
            if self.match(TK.SEMICOLON):
                continue
            methods.append(self.parse_fn_def())
        self.expect(TK.RBRACE)
        return ImplDef(trait_name=trait_name, self_type=self_type, methods=methods, generics=generics)

    def parse_trait_def(self) -> TraitDef:
        self.expect(TK.KW_TRAIT)
        name_tok = self.expect(TK.IDENT)
        
        generics = []
        if self.current().type == TK.LT:
            self.advance()
            while True:
                g_tok = self.expect(TK.IDENT)
                generics.append(g_tok.value)
                if self.match(TK.COMMA):
                    continue
                break
            self.expect(TK.GT)

        self.expect(TK.LBRACE)
        methods = []
        while self.current().type != TK.RBRACE and self.current().type != TK.EOF:
            if self.match(TK.SEMICOLON):
                continue
            doc = self.parse_doc_comment()
            self.expect(TK.KW_FN)
            m_name = self.expect(TK.IDENT)
            
            m_generics = []
            if self.current().type == TK.LT:
                self.advance()
                while True:
                    g_tok = self.expect(TK.IDENT)
                    m_generics.append(g_tok.value)
                    if self.match(TK.COMMA):
                        continue
                    break
                self.expect(TK.GT)

            self.expect(TK.LPAREN)
            params = []
            if self.current().type != TK.RPAREN:
                while True:
                    p_doc = self.parse_doc_comment()
                    p_name = self.expect(TK.IDENT)
                    self.expect(TK.COLON)
                    p_type = self.parse_type_annotation()
                    params.append(Param(name=p_name.value, type_annot=p_type, doc_comment=p_doc))
                    if self.match(TK.COMMA):
                        if self.current().type == TK.RPAREN:
                            break
                        continue
                    break
            self.expect(TK.RPAREN)

            return_type = None
            if self.match(TK.ARROW):
                return_type = self.parse_type_annotation()

            body = None
            if self.current().type == TK.LBRACE:
                body = self.parse_block()
            else:
                self.match(TK.SEMICOLON)

            fn_def = FnDef(name=m_name.value, generics=m_generics, params=params, return_type=return_type, body=body, doc_comment=doc)
            methods.append(fn_def)
        self.expect(TK.RBRACE)
        return TraitDef(name=name_tok.value, generics=generics, methods=methods)

    def parse_type_alias_def(self) -> TypeAliasDef:
        self.expect(TK.KW_TYPE)
        name_tok = self.expect(TK.IDENT)
        
        generics = []
        if self.current().type == TK.LT:
            self.advance()
            while True:
                g_tok = self.expect(TK.IDENT)
                generics.append(g_tok.value)
                if self.match(TK.COMMA):
                    continue
                break
            self.expect(TK.GT)

        self.expect(TK.ASSIGN)
        target = self.parse_type_annotation()
        self.match(TK.SEMICOLON)
        return TypeAliasDef(name=name_tok.value, generics=generics, target=target)

    def parse_block(self) -> Block:
        self.expect(TK.LBRACE)
        stmts = []
        while self.current().type != TK.RBRACE and self.current().type != TK.EOF:
            if self.match(TK.SEMICOLON):
                continue
            stmt = self.parse_statement()
            stmts.append(stmt)
            self.match(TK.SEMICOLON)
        self.expect(TK.RBRACE)
        return Block(statements=stmts)

    def parse_statement(self) -> Any:
        tok = self.current()
        if tok.type == TK.KW_LET:
            return self.parse_let_stmt()
        elif tok.type == TK.KW_RETURN:
            return self.parse_return_stmt()
        elif tok.type == TK.KW_FOR:
            return self.parse_for_stmt()
        elif tok.type == TK.KW_WHILE:
            return self.parse_while_stmt()
        elif tok.type == TK.KW_BREAK:
            self.advance()
            return BreakStmt()
        elif tok.type == TK.KW_CONTINUE:
            self.advance()
            return ContinueStmt()
        else:
            expr = self.parse_expr()
            if self.current().type == TK.ASSIGN:
                self.advance()
                value = self.parse_expr()
                return AssignExpr(target=expr, value=value)
            return expr

    def parse_let_stmt(self) -> LetStmt:
        self.expect(TK.KW_LET)
        is_mut = self.match(TK.KW_MUT)
        name_tok = self.expect(TK.IDENT)
        type_annot = None
        if self.match(TK.COLON):
            type_annot = self.parse_type_annotation()
        self.expect(TK.ASSIGN)
        value = self.parse_expr()
        return LetStmt(name=name_tok.value, is_mut=is_mut, type_annot=type_annot, value=value)

    def parse_return_stmt(self) -> ReturnStmt:
        self.expect(TK.KW_RETURN)
        value = None
        if self.current().type not in (TK.RBRACE, TK.SEMICOLON, TK.EOF):
            # Check if it's on the same line or valid expr start
            value = self.parse_expr()
        return ReturnStmt(value=value)

    def parse_for_stmt(self) -> ForStmt:
        self.expect(TK.KW_FOR)
        var_tok = self.expect(TK.IDENT)
        self.expect(TK.KW_IN)
        iterable = self.parse_expr()
        body = self.parse_block()
        return ForStmt(var=var_tok.value, iterable=iterable, body=body)

    def parse_while_stmt(self) -> WhileStmt:
        self.expect(TK.KW_WHILE)
        condition = self.parse_expr()
        body = self.parse_block()
        return WhileStmt(condition=condition, body=body)

    def parse_expr(self) -> Expr:
        return self.parse_pipeline()

    def parse_pipeline(self) -> Expr:
        expr = self.parse_binary()
        
        while self.current().type in (TK.PIPE_TOTAL, TK.PIPE_FALLIBLE, TK.PIPE_ASYNC, TK.PIPE_COLLECT):
            op_tok = self.advance()
            right = self.parse_binary()
            expr = Pipeline(left=expr, op=op_tok.value, right=right)
        return expr

    def parse_binary(self) -> Expr:
        return self.parse_equality()

    def parse_equality(self) -> Expr:
        expr = self.parse_comparison()
        while self.current().type in (TK.EQ, TK.NEQ):
            op = self.advance().value
            right = self.parse_comparison()
            expr = BinaryExpr(left=expr, op=op, right=right)
        return expr

    def parse_comparison(self) -> Expr:
        expr = self.parse_term()
        while self.current().type in (TK.LT, TK.GT, TK.LTE, TK.GTE):
            op = self.advance().value
            right = self.parse_term()
            expr = BinaryExpr(left=expr, op=op, right=right)
        return expr

    def parse_term(self) -> Expr:
        expr = self.parse_factor()
        while self.current().type in (TK.PLUS, TK.MINUS):
            op = self.advance().value
            right = self.parse_factor()
            expr = BinaryExpr(left=expr, op=op, right=right)
        return expr

    def parse_factor(self) -> Expr:
        expr = self.parse_unary()
        while self.current().type in (TK.MULTIPLY, TK.DIVIDE, TK.MODULO):
            op = self.advance().value
            right = self.parse_unary()
            expr = BinaryExpr(left=expr, op=op, right=right)
        return expr

    def parse_unary(self) -> Expr:
        if self.current().type in (TK.MINUS, TK.NOT):
            op = self.advance().value
            expr = self.parse_unary()
            return UnaryExpr(op=op, expr=expr)
        return self.parse_postfix()

    def parse_postfix(self) -> Expr:
        expr = self.parse_primary()
        while True:
            if self.current().type == TK.LPAREN:
                self.advance()
                args = []
                if self.current().type != TK.RPAREN:
                    while True:
                        args.append(self.parse_expr())
                        if self.match(TK.COMMA):
                            continue
                        break
                self.expect(TK.RPAREN)
                expr = FnCallExpr(callee=expr, args=args)
            elif self.current().type == TK.DOT:
                self.advance()
                field_tok = self.expect(TK.IDENT)
                expr = FieldAccessExpr(object=expr, field=field_tok.value)
            elif self.current().type == TK.LBRACKET:
                self.advance()
                index = self.parse_expr()
                self.expect(TK.RBRACKET)
                expr = FieldAccessExpr(object=expr, field=index) # Or IndexExpr
            elif self.current().type == TK.QUESTION:
                self.advance()
                expr = TryExpr(expr=expr)
            else:
                break
        return expr

    def parse_primary(self) -> Expr:
        tok = self.current()
        
        if tok.type in (TK.INT, TK.FLOAT, TK.STRING, TK.BOOL):
            self.advance()
            return LiteralExpr(value=tok.value, type=tok.type.name.lower())
        
        elif tok.type == TK.IDENT:
            self.advance()
            name = tok.value
            # Check for struct init: Name { field: val, ... }
            if self.current().type == TK.LBRACE:
                self.advance()
                fields = []
                while self.current().type != TK.RBRACE and self.current().type != TK.EOF:
                    f_name = self.expect(TK.IDENT)
                    self.expect(TK.COLON)
                    f_val = self.parse_expr()
                    fields.append((f_name.value, f_val))
                    self.match(TK.COMMA)
                self.expect(TK.RBRACE)
                return StructInitExpr(name=name, fields=fields)
            return IdentExpr(name=name)

        elif tok.type == TK.LPAREN:
            self.advance()
            expr = self.parse_expr()
            if self.match(TK.COMMA):
                elements = [expr]
                if self.current().type != TK.RPAREN:
                    while True:
                        elements.append(self.parse_expr())
                        if self.match(TK.COMMA):
                            continue
                        break
                self.expect(TK.RPAREN)
                return TupleExpr(elements=elements)
            self.expect(TK.RPAREN)
            return expr

        elif tok.type == TK.LBRACKET:
            self.advance()
            elements = []
            if self.current().type != TK.RBRACKET:
                while True:
                    elements.append(self.parse_expr())
                    if self.match(TK.COMMA):
                        continue
                    break
            self.expect(TK.RBRACKET)
            return ArrayExpr(elements=elements)

        elif tok.type == TK.LBRACE:
            return self.parse_block()

        elif tok.type == TK.KW_MATCH:
            return self.parse_match_expr()

        elif tok.type == TK.KW_IF:
            return self.parse_if_expr()

        elif tok.type == TK.KW_TRY:
            return self.parse_try_catch_expr()

        elif tok.type == TK.KW_FN:
            # Lambda / anonymous function
            self.advance()
            self.expect(TK.LPAREN)
            params = []
            if self.current().type != TK.RPAREN:
                while True:
                    p_name = self.expect(TK.IDENT)
                    self.expect(TK.COLON)
                    p_type = self.parse_type_annotation()
                    params.append(Param(name=p_name.value, type_annot=p_type))
                    if self.match(TK.COMMA):
                        continue
                    break
            self.expect(TK.RPAREN)
            return_type = None
            if self.match(TK.ARROW):
                return_type = self.parse_type_annotation()
            body = self.parse_block()
            return LambdaExpr(params=params, return_type=return_type, body=body)

        else:
            raise ParseError("expected expression", tok)

    def parse_match_expr(self) -> MatchExpr:
        self.expect(TK.KW_MATCH)
        subject = self.parse_expr()
        self.expect(TK.LBRACE)
        arms = []
        while self.current().type != TK.RBRACE and self.current().type != TK.EOF:
            if self.match(TK.SEMICOLON):
                continue
            pattern = self.parse_expr()
            self.expect(TK.FAT_ARROW)
            body = self.parse_expr()
            arms.append(MatchArm(pattern=pattern, body=body))
            self.match(TK.COMMA)
        self.expect(TK.RBRACE)
        return MatchExpr(subject=subject, arms=arms)

    def parse_if_expr(self) -> IfExpr:
        self.expect(TK.KW_IF)
        condition = self.parse_expr()
        then_branch = self.parse_block()
        else_branch = None
        if self.match(TK.KW_ELSE):
            if self.current().type == TK.KW_IF:
                else_branch = self.parse_if_expr()
            else:
                else_branch = self.parse_block()
        return IfExpr(condition=condition, then_branch=then_branch, else_branch=else_branch)

    def parse_try_catch_expr(self) -> TryCatchExpr:
        self.expect(TK.KW_TRY)
        try_block = self.parse_block()
        self.expect(TK.KW_CATCH)
        err_tok = self.expect(TK.IDENT)
        catch_block = self.parse_block()
        return TryCatchExpr(try_block=try_block, err_var=err_tok.value, catch_block=catch_block)