"""
C Backend Code Generator for Lateralus Language.
"""

from typing import Any, List, Optional
from lateralus_lang.ast import (
    Node,
    Program,
    FnDef,
    Expr,
    MatchExpr,
    Literal,
    Identifier,
    BinaryExpr,
    IfExpr,
    Block,
)


class CCodeGen:
    def __init__(self):
        self.indent_level = 0

    def indent(self) -> str:
        return "    " * self.indent_level

    def generate(self, node: Node) -> str:
        if isinstance(node, Program):
            return self.visit_program(node)
        elif isinstance(node, FnDef):
            return self.visit_fn_def(node)
        elif isinstance(node, MatchExpr):
            return self.visit_match_expr(node)
        elif isinstance(node, Literal):
            return str(node.value)
        elif isinstance(node, Identifier):
            return str(node.name)
        elif isinstance(node, IfExpr):
            return self.visit_if_expr(node)
        elif isinstance(node, Block):
            return self.visit_block(node)
        elif isinstance(node, BinaryExpr):
            return f"({self.generate(node.left)} {node.op} {self.generate(node.right)})"
        else:
            # Fallback for generic or unhandled nodes
            return f"/* unsupported: {type(node).__name__} */"

    def visit_program(self, node: Program) -> str:
        includes = "#include <stdio.h>\n#include <stdlib.h>\n\n"
        body = "\n\n".join(self.generate(item) for item in node.items)
        return includes + body

    def visit_fn_def(self, node: FnDef) -> str:
        ret_type = node.return_type if node.return_type else "void"
        params = ", ".join(f"{p[1]} {p[0]}" for p in node.params)
        body_str = self.generate(node.body)
        return f"{ret_type} {node.name}({params}) {{\n{body_str}\n}}"

    def visit_block(self, node: Block) -> str:
        self.indent_level += 1
        statements = []
        for stmt in node.statements:
            statements.append(f"{self.indent()}{self.generate(stmt)};")
        if node.expr:
            statements.append(f"{self.indent()}return {self.generate(node.expr)};")
        self.indent_level -= 1
        return "\n".join(statements)

    def visit_if_expr(self, node: IfExpr) -> str:
        cond = self.generate(node.condition)
        then_branch = self.generate(node.then_branch)
        result = f"if ({cond}) {{\n{then_branch}\n{self.indent()}}}"
        if node.else_branch:
            else_branch = self.generate(node.else_branch)
            result += f" else {{\n{else_branch}\n{self.indent()}}}"
        return result

    def visit_match_expr(self, node: MatchExpr) -> str:
        """
        Generates C code for a match expression.
        Translates match arms into a switch-case statement or if-else chain.
        """
        subject = self.generate(node.subject)
        
        # If there are arms, translate them into a series of if-else or switch statements.
        # For general expressions, an if-else chain is safest and most flexible in C.
        lines = []
        lines.append(f"({subject})")
        
        # Build an equivalent nested conditional expression or statement block
        # To be robust as an expression or statement block:
        # We can emit an inline block or standard switch/if-else logic.
        arms_code = []
        for i, arm in enumerate(node.arms):
            pattern_str = self.generate(arm.pattern)
            body_str = self.generate(arm.body)
            if i == 0:
                arms_code.append(f"if ({subject} == {pattern_str}) {{ {body_str} }}")
            else:
                arms_code.append(f"else if ({subject} == {pattern_str}) {{ {body_str} }}")
        
        if node.default_arm:
            default_str = self.generate(node.default_arm.body)
            arms_code.append(f"else {{ {default_str} }}")

        return "/* match expression */\n" + " ".join(arms_code)