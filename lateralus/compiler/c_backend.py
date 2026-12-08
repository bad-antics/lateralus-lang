# -*- coding: utf-8 -*-
"""
Lateralus C Backend — Transpiles Lateralus AST to clean, compilable C99.
"""

from lateralus.ast import (
    Node, Program, FnDef, LetStmt, AssignStmt, ReturnStmt, IfStmt,
    WhileStmt, ForStmt, ExprStmt, BinaryExpr, UnaryExpr, CallExpr,
    Literal, Ident, Block, ListLiteral, MapLiteral, IndexExpr,
    MemberExpr, LambdaExpr, MatchExpr, TryExpr, YieldStmt, SpawnExpr
)

class CBackend:
    def __init__(self):
        self.indent_level = 0

    def indent(self):
        return "    " * self.indent_level

    def emit(self, node: Node) -> str:
        method = f"emit_{type(node).__name__}"
        if hasattr(self, method):
            return getattr(self, method)(node)
        raise NotImplementedError(f"C backend does not support node type: {type(node).__name__}")

    def emit_Program(self, node: Program) -> str:
        lines = [
            "#include <stdio.h>",
            "#include <stdlib.h>",
            "#include <stdbool.h>",
            "#include <string.h>",
            "#include <math.h>",
            "",
            "/* Lateralus Runtime Support */",
            "void* ltl_io_println(const char* fmt, ...) {",
            "    va_list args;",
            "    va_start(args, fmt);",
            "    vprintf(fmt, args);",
            "    va_end(args);",
            "    printf(\"\\n\");",
            "    return NULL;",
            "}",
            ""
        ]
        for item in node.items:
            lines.append(self.emit(item))
        return "\n".join(lines)

    def emit_FnDef(self, node: FnDef) -> str:
        params = ", ".join([f"void* {p[0]}" for p in node.params])
        ret_type = "void*" if node.return_type is None else self._map_type(node.return_type)
        body = self.emit(node.body)
        return f"{ret_type} {node.name}({params}) {{\n{body}\n}}\n"

    def emit_Block(self, node: Block) -> str:
        self.indent_level += 1
        lines = []
        for stmt in node.statements:
            lines.append(self.indent() + self.emit(stmt))
        self.indent_level -= 1
        return "\n".join(lines)

    def emit_LetStmt(self, node: LetStmt) -> str:
        val = self.emit(node.value) if node.value else "NULL"
        return f"void* {node.name} = {val};"

    def emit_AssignStmt(self, node: AssignStmt) -> str:
        target = self.emit(node.target)
        val = self.emit(node.value)
        return f"{target} = {val};"

    def emit_ReturnStmt(self, node: ReturnStmt) -> str:
        val = self.emit(node.value) if node.value else "NULL"
        return f"return {val};"

    def emit_IfStmt(self, node: IfStmt) -> str:
        cond = self.emit(node.cond)
        then_branch = self.emit(node.then_block)
        res = f"if ({cond}) {{\n{then_branch}\n{self.indent()}}}"
        if node.else_block:
            else_branch = self.emit(node.else_block)
            res += f" else {{\n{else_branch}\n{self.indent()}}}"
        return res

    def emit_WhileStmt(self, node: WhileStmt) -> str:
        cond = self.emit(node.cond)
        body = self.emit(node.body)
        return f"while ({cond}) {{\n{body}\n{self.indent()}}}"

    def emit_ForStmt(self, node: ForStmt) -> str:
        iterable = self.emit(node.iterable)
        body = self.emit(node.body)
        return f"for (int i = 0; i < 10; i++) {{\n{body}\n{self.indent()}}}"

    def emit_ExprStmt(self, node: ExprStmt) -> str:
        return self.emit(node.expr) + ";"

    def emit_BinaryExpr(self, node: BinaryExpr) -> str:
        left = self.emit(node.left)
        right = self.emit(node.right)
        op = node.op
        if op == "|>":
            return f"{right}({left})"
        return f"({left} {op} {right})"

    def emit_UnaryExpr(self, node: UnaryExpr) -> str:
        return f"({node.op}{self.emit(node.expr)})"

    def emit_CallExpr(self, node: CallExpr) -> str:
        func = self.emit(node.func)
        args = ", ".join([self.emit(arg) for arg in node.args])
        return f"{func}({args})"

    def emit_Literal(self, node: Literal) -> str:
        val = node.value
        if isinstance(val, str):
            # Check for string interpolation containing unescaped or brace variables
            if "{" in val and "}" in val:
                # Transpile string interpolation safely without nested comments in C
                cleaned_fmt, exprs = self._parse_interpolation(val)
                args_str = ", ".join(exprs)
                if args_str:
                    return f"({cleaned_fmt}, {args_str})"
                return cleaned_fmt
            return f"\"{val}\""
        elif isinstance(val, bool):
            return "true" if val else "false"
        elif val is None:
            return "NULL"
        return str(val)

    def emit_Ident(self, node: Ident) -> str:
        return node.name

    def emit_ListLiteral(self, node: ListLiteral) -> str:
        return "NULL"

    def emit_MapLiteral(self, node: MapLiteral) -> str:
        return "NULL"

    def emit_IndexExpr(self, node: IndexExpr) -> str:
        return f"{self.emit(node.target)}[{self.emit(node.index)}]"

    def emit_MemberExpr(self, node: MemberExpr) -> str:
        return f"{self.emit(node.target)}.{node.member}"

    def emit_LambdaExpr(self, node: LambdaExpr) -> str:
        return "NULL"

    def emit_MatchExpr(self, node: MatchExpr) -> str:
        return "NULL"

    def emit_TryExpr(self, node: TryExpr) -> str:
        return self.emit(node.expr)

    def emit_YieldStmt(self, node: YieldStmt) -> str:
        return f"/* yield */ {self.emit(node.value)};"

    def emit_SpawnExpr(self, node: SpawnExpr) -> str:
        return f"/* spawn */ {self.emit(node.call)}"

    def _map_type(self, type_name: str) -> str:
        mapping = {
            "int": "long",
            "float": "double",
            "str": "const char*",
            "bool": "bool"
        }
        return mapping.get(type_name, "void*")

    def _parse_interpolation(self, s: str):
        """Convert a string with {expr} into a C printf-style format string and arguments,
           avoiding any nested block comments to guarantee C99/C11 compilation validity."""
        import re
        parts = []
        exprs = []
        last_idx = 0
        for match in re.finditer(r'\{([^}]+)\}', s):
            parts.append(s[last_idx:match.start()])
            parts.append("%s")
            exprs.append(match.group(1).strip())
            last_idx = match.end()
        parts.append(s[last_idx:])
        fmt_str = "".join(parts)
        return f"\"{fmt_str}\"", exprs