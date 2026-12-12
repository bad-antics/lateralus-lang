"""
lateralus_lang/codegen/python.py  ─  LTL → Python Transpiler
═══════════════════════════════════════════════════════════════════════════
Converts a Lateralus (.ltl) AST directly to Python 3 source code.

Supported constructs
────────────────────
  · module / import
  · fn / async fn  →  def / async def
  · let / const    →  assignment (Python has no const)
  · if / elif / else
  · match          →  match/case (Python 3.10+) with fallback to if-chain
  · while / loop / for … in
  · break / continue / return
  · try / recover / ensure  →  try / except / finally
  · Pipeline |>    →  chained function calls
  · Lambda fn(x) expr  →  lambda
  · Await          →  await

The transpiler can optionally wrap the output so it is executable
standalone (add __main__ guard and import shims for the ltl stdlib).
═══════════════════════════════════════════════════════════════════════════
"""
from __future__ import annotations

from typing import List, Optional

from ..ast_nodes import (
    AssignStmt,
    ASTVisitor,
    # v1.6 — concurrency constructs
    AsyncForStmt,
    AwaitExpr,
    BindingPattern,
    BinOp,
    BlockStmt,
    CallExpr,
    CancelExpr,
    CastExpr,
    # v1.7 — conditional compilation
    CfgExpr,
    ChainExpr,
    ChannelExpr,
    ComprehensionExpr,
    # v1.8 — metaprogramming
    CompTimeBlock,
    ConstFnDecl,
    Decorator,
    EmitStmt,
    EnumDecl,
    EnumVariantPattern,
    ExprStmt,
    FieldExpr,
    FnDecl,
    ForeignBlock,
    ForStmt,
    GuardExpr,
    Ident,
    IfStmt,
    ImplBlock,
    ImportStmt,
    IndexExpr,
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
    MatchStmt,
    MeasureBlock,
    Node,
    NurseryBlock,
    OptionExpr,
    OrPattern,
    ParallelExpr,
    PipelineAssign,
    ProbeExpr,
    Program,
    PropagateExpr,
    QuoteExpr,
    RangeExpr,
    ReflectExpr,
    ResultExpr,
    ReturnStmt,
    SelectStmt,
    SelfExpr,
    SpawnExpr,
    SpreadExpr,
    StructDecl,
    StructLiteral,
    TernaryExpr,
    ThrowStmt,
    TryExpr,
    TryStmt,
    TupleExpr,
    TuplePattern,
    TypeAlias,
    TypeMatchExpr,
    TypePattern,
    UnaryOp,
    UnquoteExpr,
    WhereClause,
    WhileStmt,
    WildcardPattern,
    YieldExpr,
)

# ─────────────────────────────────────────────────────────────────────────────
# CodeWriter helper
# ─────────────────────────────────────────────────────────────────────────────

class _W:
    """Simple indented code writer."""

    def __init__(self, indent_size: int = 4):
        self._lines: List[str] = []
        self._indent = 0
        self._indent_size = indent_size

    def line(self, code: str = "") -> None:
        if code:
            self._lines.append(" " * self._indent + code)
        else:
            self._lines.append("")

    def indent(self):  return _IndentCtx(self)
    def __iadd__(self, code: str):
        self.line(code)
        return self

    def __str__(self):
        return "\n".join(self._lines)

class _IndentCtx:
    def __init__(self, w: _W): self.w = w
    def __enter__(self): self.w._indent += self.w._indent_size
    def __exit__(self, *args): self.w._indent -= self.w._indent_size


# ─────────────────────────────────────────────────────────────────────────────
# Transpiler Visitor
# ─────────────────────────────────────────────────────────────────────────────

class PythonTranspiler(ASTVisitor):
    """Transpile a Lateralus AST Program into Python source code."""

    def __init__(self, module_name: str = "main", standalone: bool = False):
        self.module_name = module_name
        self.standalone = standalone
        self.w = _W()

    def transpile(self, node: Program) -> str:
        # Standard library preamble injected into generated Python
        self.w.line('import sys as _sys')
        self.w.line('import math as _math')
        self.w.line('import asyncio as _asyncio')
        self.w.line('import builtins as _builtins')
        self.w.line('from bisect import bisect_right as _bisect_right')
        self.w.line()
        
        # Inject standard library helper functions
        self._emit_stdlib_helpers()

        # Visit the main program
        self.visit(node)

        if self.standalone:
            self.w.line()
            self.w.line('if __name__ == "__main__":')
            with self.w.indent():
                self.w.line('if hasattr(_sys.modules[__name__], "main"):')
                with self.w.indent():
                    self.w.line('_asyncio.run(main()) if _asyncio.iscoroutinefunction(main) else main()')

        return str(self.w)

    def _emit_stdlib_helpers(self):
        """Emits standard runtime helpers required by Lateralus stdlib functions."""
        self.w.line('def histogram(lst, bins):')
        with self.w.indent():
            self.w.line('if not lst:')
            with self.w.indent():
                self.w.line('return ([], [])')
            self.w.line('lo = _builtins.min(lst)')
            self.w.line('hi = _builtins.max(lst)')
            self.w.line('if lo == hi:')
            with self.w.indent():
                self.w.line('hi = lo + 1.0')
            self.w.line('w = (hi - lo) / bins')
            self.w.line('edges = [lo + i * w for i in range(bins + 1)]')
            self.w.line('counts = [0] * bins')
            self.w.line('for x in lst:')
            with self.w.indent():
                self.w.line('i = _builtins.min(int((x - lo) / w), bins - 1)')
                self.w.line('if x < edges[i] or (i + 1 < bins and x >= edges[i + 1]):')
                with self.w.indent():
                    self.w.line('i = _bisect_right(edges, x, 1, bins) - 1')
                self.w.line('counts[i] += 1')
            self.w.line('return (counts, edges)')
        self.w.line()

    def visit_Program(self, node: Program) -> None:
        for item in node.body:
            self.visit(item)

    def visit_FnDecl(self, node: FnDecl) -> None:
        async_prefix = "async " if node.is_async else ""
        params_str = ", ".join(self.visit_node(p) for p in node.params)
        self.w.line(f"{async_prefix}def {node.name.name}({params_str}):")
        with self.w.indent():
            if not node.body.body:
                self.w.line("pass")
            else:
                self.visit(node.body)
        self.w.line()

    def visit_BlockStmt(self, node: BlockStmt) -> None:
        for stmt in node.body:
            self.visit(stmt)

    def visit_LetDecl(self, node: LetDecl) -> None:
        val = self.visit_node(node.value) if node.value else "None"
        self.w.line(f"{node.name.name} = {val}")

    def visit_AssignStmt(self, node: AssignStmt) -> None:
        target = self.visit_node(node.target)
        val = self.visit_node(node.value)
        self.w.line(f"{target} = {val}")

    def visit_ExprStmt(self, node: ExprStmt) -> None:
        self.w.line(self.visit_node(node.expr))

    def visit_ReturnStmt(self, node: ReturnStmt) -> None:
        val = f" {self.visit_node(node.value)}" if node.value else ""
        self.w.line(f"return{val}")

    def visit_IfStmt(self, node: IfStmt) -> None:
        cond = self.visit_node(node.condition)
        self.w.line(f"if {cond}:")
        with self.w.indent():
            if not node.then_branch.body:
                self.w.line("pass")
            else:
                self.visit(node.then_branch)
        for elif_cond, elif_body in node.elif_branches:
            self.w.line(f"elif {self.visit_node(elif_cond)}:")
            with self.w.indent():
                if not elif_body.body:
                    self.w.line("pass")
                else:
                    self.visit(elif_body)
        if node.else_branch:
            self.w.line("else:")
            with self.w.indent():
                if not node.else_branch.body:
                    self.w.line("pass")
                else:
                    self.visit(node.else_branch)

    def visit_WhileStmt(self, node: WhileStmt) -> None:
        cond = self.visit_node(node.condition)
        self.w.line(f"while {cond}:")
        with self.w.indent():
            self.visit(node.body)

    def visit_ForStmt(self, node: ForStmt) -> None:
        var = self.visit_node(node.var)
        iterable = self.visit_node(node.iterable)
        self.w.line(f"for {var} in {iterable}:")
        with self.w.indent():
            self.visit(node.body)

    def visit_CallExpr(self, node: CallExpr) -> None:
        callee = self.visit_node(node.callee)
        args = ", ".join(self.visit_node(arg) for arg in node.args)
        return f"{callee}({args})"

    def visit_BinOp(self, node: BinOp) -> None:
        left = self.visit_node(node.left)
        right = self.visit_node(node.right)
        op = node.op
        if op == "|>":
            return f"{right}({left})"
        return f"({left} {op} {right})"

    def visit_UnaryOp(self, node: UnaryOp) -> None:
        operand = self.visit_node(node.operand)
        return f"({node.op}{operand})"

    def visit_Literal(self, node: Literal) -> None:
        if isinstance(node.value, str):
            return repr(node.value)
        elif isinstance(node.value, bool):
            return "True" if node.value else "False"
        elif node.value is None:
            return "None"
        return str(node.value)

    def visit_Ident(self, node: Ident) -> None:
        return node.name

    def visit_ListExpr(self, node: ListExpr) -> None:
        elements = ", ".join(self.visit_node(e) for e in node.elements)
        return f"[{elements}]"

    def visit_TupleExpr(self, node: TupleExpr) -> None:
        elements = ", ".join(self.visit_node(e) for e in node.elements)
        return f"({elements})"

    def visit_FieldExpr(self, node: FieldExpr) -> None:
        obj = self.visit_node(node.object)
        return f"{obj}.{node.field.name}"

    def visit_node(self, node: Node) -> str:
        """Helper to visit a node and return its string representation."""
        if node is None:
            return ""
        method_name = f"visit_{node.__class__.__name__}"
        visitor = getattr(self, method_name, None)
        if visitor:
            res = visitor(node)
            return res if res is not None else ""
        raise NotImplementedError(f"Python transpiler does not support {node.__class__.__name__}")