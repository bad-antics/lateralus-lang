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
        self.line(code); return self

    def getvalue(self) -> str:
        return "\n".join(self._lines)


class _IndentCtx:
    def __init__(self, w: _W): self.w = w
    def __enter__(self): self.w._indent += self.w._indent_size
    def __exit__(self, *_): self.w._indent -= self.w._indent_size


# ─────────────────────────────────────────────────────────────────────────────
# Python transpiler
# ─────────────────────────────────────────────────────────────────────────────

_PY_BUILTINS = {"int", "float", "str", "bool", "len", "print", "input",
                "range", "enumerate", "zip", "map", "filter", "list", "dict",
                "tuple", "set", "sum", "min", "max", "abs", "round",
                "isinstance", "type", "hasattr", "getattr", "setattr",
                "open", "sorted", "reversed", "any", "all"}


def _stdlib_search_dirs() -> list:
    """Directories that may hold stdlib/*.ltl sources.

    First the source checkout this file lives in, then the location a
    wheel install would have put its data files.
    """
    import sys
    from pathlib import Path
    here = Path(__file__).resolve()
    return [here.parents[2] / "stdlib",
            Path(sys.prefix) / "share" / "lateralus" / "stdlib"]


_STDLIB_SRC_CACHE: dict = {}
_STDLIB_SRC_LOADING: set = set()


def _transpile_stdlib_module(name: str) -> Optional[str]:
    """Transpiled Python for stdlib/<name>.ltl, or None.

    Returns None when there is no such module, the name is not a plain
    identifier, or the module does not compile — the caller then falls
    back to the previous behaviour (a plain Python import), so
    `import json` keeps meaning Python's json module.
    """
    if not name.isidentifier() or name in _STDLIB_SRC_LOADING:
        return None
    if name in _STDLIB_SRC_CACHE:
        return _STDLIB_SRC_CACHE[name]
    path = next((d / f"{name}.ltl" for d in _stdlib_search_dirs()
                 if (d / f"{name}.ltl").is_file()), None)
    src: Optional[str] = None
    if path is not None:
        from ..compiler import Compiler, Target
        _STDLIB_SRC_LOADING.add(name)
        try:
            res = Compiler().compile_file(str(path), Target.PYTHON)
            if res.ok and res.python_src:
                src = res.python_src
        except Exception:
            src = None
        finally:
            _STDLIB_SRC_LOADING.discard(name)
    _STDLIB_SRC_CACHE[name] = src
    return src


class PythonTranspiler(ASTVisitor):

    def __init__(self, use_match_stmt: bool = True):
        self._w    = _W()
        self._use_match = use_match_stmt
        self._lambda_counter = 0
        self._hoisted_lambdas: list[str] = []

    def transpile(self, program: Program) -> str:
        # Pre-scan: collect impl blocks keyed by type name so they can be
        # injected into the matching class body when the struct is emitted.
        self._impl_map: dict = {}
        for stmt in program.body:
            if isinstance(stmt, ImplBlock):
                self._impl_map.setdefault(stmt.type_name, []).extend(stmt.methods)

        self._w += "# ── Generated by LATERALUS Compiler (ltlc) v1.6 ──"
        self._w += "# Source: Lateralus (.ltl)  →  Python 3.10+"
        self._w += ""
        # Defer annotation evaluation so type aliases used in annotations
        # don't require the alias to be defined before the annotated class/fn.
        self._w += "from __future__ import annotations"
        self._w += "import sys as _sys"
        self._w += "import asyncio as _asyncio"
        self._w += "import time as _time"
        self._w += "import functools as _functools"
        self._w += "from dataclasses import dataclass as _dataclass, field as _field"
        self._w += "from enum import Enum as _Enum"
        # v1.6 concurrency imports
        self._w += "from lateralus_lang.async_runtime import ("
        self._w += "    Channel as _Channel, CancellationToken as _CancellationToken,"
        self._w += "    Nursery as _Nursery, parallel_map as _parallel_map,"
        self._w += "    parallel_filter as _parallel_filter, parallel_reduce as _parallel_reduce,"
        self._w += "    select as _select,"
        self._w += ")"
        self._w += "from abc import ABC as _ABC, abstractmethod as _abstractmethod"
        self._w += "from functools import lru_cache as _lru_cache"
        self._w += ""
        # v1.8 — reflection runtime helper
        self._w += "def _type_info(name):"
        self._w += "    import sys as _sys"
        self._w += "    _frame = _sys._getframe(1)"
        self._w += "    _cls = _frame.f_locals.get(name) or _frame.f_globals.get(name)"
        self._w += "    if _cls is None: return {'name': name, 'kind': 'unknown', 'fields': [], 'methods': []}"
        self._w += "    _fields = list(getattr(_cls, '__dataclass_fields__', {}).keys()) if hasattr(_cls, '__dataclass_fields__') else [f for f in dir(_cls) if not f.startswith('_')]"
        self._w += "    _methods = [m for m in dir(_cls) if callable(getattr(_cls, m, None)) and not m.startswith('_')]"
        self._w += "    _kind = 'enum' if issubclass(_cls, _Enum) else 'struct'"
        self._w += "    return {'name': name, 'kind': _kind, 'fields': _fields, 'methods': _methods}"
        self._w += ""
        # ── stdlib shims ──────────────────────────────────────────────────────
        self._w += "# ── LATERALUS stdlib shims ──────────────────────────────"
        self._w += "import builtins as _builtins"
        self._w += "_map_orig    = _builtins.map"
        self._w += "_filter_orig = _builtins.filter"
        self._w += ""
        self._w += "class _IoModule:"
        self._w += "    @staticmethod"
        self._w += "    def print(*a, **kw): _builtins.print(*a, **kw)"
        self._w += "    @staticmethod"
        self._w += "    def println(*a, **kw): _builtins.print(*a, **kw)"
        self._w += "    @staticmethod"
        self._w += "    def input(prompt=''): return _builtins.input(prompt)"
        self._w += "    @staticmethod"
        self._w += "    def read_file(path): return open(path).read()"
        self._w += "    @staticmethod"
        self._w += "    def write_file(path, data): open(path, 'w').write(data)"
        self._w += "_io = _IoModule()"
        self._w += "_math = __import__('math')"
        self._w += "sqrt = _math.sqrt"
        self._w += "sin = _math.sin"
        self._w += "cos = _math.cos"
        self._w += "tan = _math.tan"
        self._w += "log = _math.log"
        self._w += "exp = _math.exp"
        self._w += "floor = _math.floor"
        self._w += "ceil = _math.ceil"
        self._w += "PI = _math.pi"
        self._w += "E = _math.e"
        self._w += "chr = _builtins.chr"
        self._w += "ord = _builtins.ord"
        self._w += "none = None    # Lateralus alias for Python None"
        self._w += "null = None    # Lateralus alias for Python None"
        self._w += "keys = lambda d: list(d.keys())"
        self._w += "values = lambda d: list(d.values())"
        self._w += "sorted = _builtins.sorted"
        self._w += "def map_new(): return {}"
        self._w += "def map_get(d, k, default=None): return d.get(k, default)"
        self._w += "def map_set(d, k, v): d[k] = v; return d"
        self._w += "def map_has(d, k): return k in d"
        self._w += "def map_del(d, k): d.pop(k, None); return d"
        self._w += "def contains(collection, item): return (item in collection) if not isinstance(collection, dict) else (item in collection)"
        self._w += "def not_contains(collection, item): return item not in collection"
        self._w += ""
        # Pipeline-friendly value-first builtins
        self._w += "# ── Pipeline-friendly & core builtins ───────────────────"
        self._w += "def map(iterable, fn):    return list(_map_orig(fn, iterable))"
        self._w += "def filter(iterable, fn): return list(_filter_orig(fn, iterable))"
        self._w += "def reduce(lst, init, fn):"
        self._w += "    acc = init"
        self._w += "    for _x in lst: acc = fn(acc, _x)"
        self._w += "    return acc"
        self._w += "def push(lst, item):      return lst + [item]"
        self._w += "def pop(lst):             return (lst[:-1], lst[-1]) if lst else (lst, None)"
        self._w += "def slice(s, start, end): return s[start:end]"
        self._w += "def list_copy(lst):       return list(lst)"
        self._w += "def list_set(lst, i, v):  r = list(lst); r[i] = v; return r"
        self._w += "def slice_list(lst, s, e):return lst[s:e]"
        self._w += "def str_upper(s):         return s.upper()"
        self._w += "def str_lower(s):         return s.lower()"
        self._w += "def str_trim(s):          return s.strip()"
        self._w += "def str_split(s, sep):    return s.split(sep)"
        self._w += "def str_join(lst, sep):   return sep.join(lst)"
        self._w += "def join(lst, sep=''):    return sep.join(str(x) for x in lst)"
        self._w += "def str_replace(s, a, b): return s.replace(a, b)"
        self._w += "def str_contains(s, sub): return sub in s"
        self._w += "def str_starts_with(s, p):return s.startswith(p)"
        self._w += "def str_ends_with(s, p):  return s.endswith(p)"
        self._w += "def pad_left(s, n, c=' '): return str(s).rjust(n, c)"
        self._w += "def pad_right(s, n, c=' '):return str(s).ljust(n, c)"
        self._w += "def pad_center(s, n, c=' '):return str(s).center(n, c)"
        self._w += "def format_int(n, width=0):return str(n).rjust(width) if width else str(n)"
        self._w += "def format_float(n, prec=2):return f'{n:.{prec}f}'"
        self._w += "def to_str(v):            return _builtins.str(v)"
        self._w += "def to_int(v):            return _builtins.int(v)"
        self._w += "def to_float(v):          return _builtins.float(v)"
        self._w += "def to_bool(v):           return _builtins.bool(v)"
        self._w += "def println(*a):          _builtins.print(*a)"
        self._w += "def print_ltl(*a):        _builtins.print(*a, end='')"
        self._w += "def len(v):               return _builtins.len(v)"
        self._w += "def abs(v):               return _builtins.abs(v)"
        self._w += "def sum(lst):             return _builtins.sum(lst)"
        self._w += "def idiv(a, b):           return a // b"
        self._w += "def imod(a, b):           return a % b"
        self._w += "def divmod(a, b):         return [a // b, a % b]"
        self._w += "def sign(v):              return 0 if v == 0 else (1 if v > 0 else -1)"
        self._w += "def gcd(a, b):            import math as _m; return _m.gcd(_builtins.int(a), _builtins.int(b))"
        self._w += "def lcm(a, b):            import math as _m; return _m.lcm(_builtins.int(a), _builtins.int(b))"
        self._w += "def is_even(n):           return n % 2 == 0"
        self._w += "def is_odd(n):            return n % 2 != 0"
        self._w += "def clamp(v, lo, hi):     return (lo if v < lo else (hi if v > hi else v))"
        self._w += "def min(*a,**kw):         return _builtins.min(*a,**kw)"
        self._w += "def max(*a,**kw):         return _builtins.max(*a,**kw)"
        self._w += "def range_ltl(s, e, step=1): return list(_builtins.range(s, e, step))"
        self._w += "def sort(lst, key=None, rev=False): return sorted(lst, key=key, reverse=rev)"
        self._w += "def sort_by(lst, key):            return sorted(lst, key=key)"
        self._w += "def reverse(lst):         return list(reversed(lst))"
        self._w += "def flatten(lst):         return [x for sub in lst for x in (sub if isinstance(sub, list) else [sub])]"
        self._w += "def unique(lst):          seen=set(); return [x for x in lst if not (x in seen or seen.add(x))]"
        self._w += "def zip_lists(*lsts):     return list(_builtins.zip(*lsts))"
        self._w += "def zip(*lsts):           return list(_builtins.zip(*lsts))"
        self._w += "def chunk(lst, n):        return [lst[i:i+n] for i in range(0, len(lst), n)]"
        self._w += "def enumerate_list(lst):  return [[i, v] for i, v in _builtins.enumerate(lst)]"
        self._w += "def foldl(lst, init, fn): return _functools.reduce(fn, lst, init)"
        self._w += "def repeat_str(s, n):     return s * n"
        self._w += "def count(lst, pred=None): return sum(1 for x in lst if (pred(x) if pred else True))"
        self._w += "def take(lst, n):          return lst[:n]"
        self._w += "def drop(lst, n):          return lst[n:]"
        self._w += "def first(lst):            return lst[0] if lst else None"
        self._w += "def last(lst):             return lst[-1] if lst else None"
        self._w += "def group_by(lst, key):   d={}; [d.setdefault(key(x), []).append(x) for x in lst]; return d"
        self._w += "def assert_eq(a, b, msg=None):"
        self._w += "    if a != b: raise AssertionError(msg or f'assert_eq failed: {a!r} != {b!r}')"
        self._w += "def assert_ne(a, b, msg=None):"
        self._w += "    if a == b: raise AssertionError(msg or f'assert_ne failed: {a!r} == {b!r}')"
        self._w += "def assert_true(v, msg=None):"
        self._w += "    if not v: raise AssertionError(msg or f'assert_true failed: {v!r}')"
        self._w += ""
        # Lateralus exception type aliases (map to Python equivalents)
        self._w += "# ── Exception type aliases ──────────────────────────────"
        self._w += "DivisionError  = ZeroDivisionError"
        self._w += "NotFoundError  = FileNotFoundError"
        self._w += "DomainError    = ValueError"
        self._w += "RangeError     = IndexError"
        self._w += "NullError      = AttributeError"
        self._w += "ParseError     = ValueError"
        self._w += "NetworkError   = ConnectionError"
        self._w += ""
        # ── v1.4 preamble: Result/Ok/Err, LtlError, complex, matrix, stats, numerics, crypto ──
        self._w += "# ── Result / Option / Error types ─────────────────────────"
        self._w += "import cmath as _cmath, functools as _functools2"
        self._w += "import hashlib as _hl, hmac as _hmac, base64 as _b64, uuid as _uuid2"
        self._w += "class _LtlResult: __slots__ = ()"
        self._w += "class Ok(_LtlResult):"
        self._w += "    __slots__ = ('value', 'ok')"
        self._w += "    __match_args__ = ('value',)"
        self._w += "    def __init__(self, v): self.value=v; self.ok=True"
        self._w += "    def __repr__(self): return f'Ok({self.value!r})'"
        self._w += "    def unwrap(self): return self.value"
        self._w += "    def unwrap_or(self, d): return self.value"
        self._w += "    def map(self, fn): return Ok(fn(self.value))"
        self._w += "    def is_ok(self): return True"
        self._w += "    def is_err(self): return False"
        self._w += "class Err(_LtlResult):"
        self._w += "    __slots__ = ('error', 'ok')"
        self._w += "    __match_args__ = ('error',)"
        self._w += "    def __init__(self, e): self.error=e; self.ok=False"
        self._w += "    def __repr__(self): return f'Err({self.error!r})'"
        self._w += "    def unwrap(self): raise self.error if isinstance(self.error, BaseException) else LtlError(str(self.error))"
        self._w += "    def unwrap_or(self, d): return d"
        self._w += "    def map(self, fn): return self"
        self._w += "    def is_ok(self): return False"
        self._w += "    def is_err(self): return True"
        self._w += "def Result(v): return Ok(v) if not isinstance(v, BaseException) else Err(v)"
        # v1.5 — Option type
        self._w += "class _LtlOption: __slots__ = ()"
        self._w += "class Some(_LtlOption):"
        self._w += "    __slots__ = ('value',)"
        self._w += "    __match_args__ = ('value',)"
        self._w += "    def __init__(self, v): self.value = v"
        self._w += "    def __repr__(self): return f'Some({self.value!r})'"
        self._w += "    def unwrap(self): return self.value"
        self._w += "    def unwrap_or(self, d): return self.value"
        self._w += "    def is_some(self): return True"
        self._w += "    def is_none(self): return False"
        self._w += "class _NoneType(_LtlOption):"
        self._w += "    __slots__ = ()"
        self._w += "    def __repr__(self): return 'None_'"
        self._w += "    def unwrap(self): raise LtlError('unwrap called on None_')"
        self._w += "    def unwrap_or(self, d): return d"
        self._w += "    def is_some(self): return False"
        self._w += "    def is_none(self): return True"
        self._w += "None_ = _NoneType()  # singleton"
        self._w += "def Option(v): return Some(v) if v is not None else None_"
        self._w += ""
        self._w += "class _PropagateSignal(BaseException):"
        self._w += "    def __init__(self, e): self.ltl_error = e"
        self._w += "def _ltl_propagate(v):"
        self._w += "    if isinstance(v, Err): raise _PropagateSignal(v.error)"
        self._w += "    if v is None: raise _PropagateSignal(LtlError('null value propagated with ?'))"
        self._w += "    if isinstance(v, Ok): return v.value"
        self._w += "    return v"
        self._w += "class LtlError(Exception):"
        self._w += "    def __init__(self, msg, code=0, ctx=None, cause=None):"
        self._w += "        super().__init__(msg); self.message=msg; self.code=code"
        self._w += "        self.ctx=dict(ctx or {}); self.cause=cause"
        self._w += "    def caused_by(self, e): return LtlError(self.message, self.code, self.ctx, e)"
        self._w += "    def with_context(self, **kw): return LtlError(self.message, self.code, {**self.ctx, **kw}, self.cause)"
        self._w += "    def format(self):"
        self._w += "        ln=[f'LtlError: {self.message}'+(f' (code={self.code})' if self.code else '')]"
        self._w += "        ln+=[f'  {k}: {v}' for k,v in self.ctx.items()]"
        self._w += "        if self.cause: ln.append(f'  caused by: {self.cause}')"
        self._w += "        return '\\n'.join(ln)"
        self._w += "    def __repr__(self): return f'LtlError({self.message!r})'"
        self._w += ""
        self._w += "# ── Complex numbers ─────────────────────────────────────────"
        self._w += "def complex_new(r, i=0.0): return complex(r, i)"
        self._w += "def re(c): return c.real if isinstance(c, complex) else float(c)"
        self._w += "def im(c): return c.imag if isinstance(c, complex) else 0.0"
        self._w += "def conj(c): return c.conjugate() if isinstance(c, complex) else c"
        self._w += "def magnitude(c): return abs(c)"
        self._w += "def phase(c): return _cmath.phase(c) if isinstance(c, complex) else 0.0"
        self._w += "def polar(c): p=_cmath.polar(c); return [p[0],p[1]]"
        self._w += "def rect(r,t): return _cmath.rect(r,t)"
        self._w += ""
        self._w += "# ── Matrix ───────────────────────────────────────────────────"
        self._w += "class Matrix:"
        self._w += "    def __init__(self, data):"
        self._w += "        if isinstance(data, Matrix): data = data.data"
        self._w += "        self.data=[list(r) for r in data]"
        self._w += "        self.rows=len(self.data); self.cols=len(self.data[0]) if self.data else 0"
        self._w += "    def __add__(self,o):"
        self._w += "        if isinstance(o,Matrix): return Matrix([[self.data[i][j]+o.data[i][j] for j in range(self.cols)] for i in range(self.rows)])"
        self._w += "        return Matrix([[v+o for v in r] for r in self.data])"
        self._w += "    def __sub__(self,o):"
        self._w += "        if isinstance(o,Matrix): return Matrix([[self.data[i][j]-o.data[i][j] for j in range(self.cols)] for i in range(self.rows)])"
        self._w += "        return Matrix([[v-o for v in r] for r in self.data])"
        self._w += "    def __mul__(self,o):"
        self._w += "        if isinstance(o,(int,float)): return Matrix([[v*o for v in r] for r in self.data])"
        self._w += "        if isinstance(o,Matrix):"
        self._w += "            nr,ns,nc=self.rows,self.cols,o.cols"
        self._w += "            return Matrix([[sum(self.data[i][k]*o.data[k][j] for k in range(ns)) for j in range(nc)] for i in range(nr)])"
        self._w += "        raise TypeError(f'cannot multiply Matrix by {type(o)}')"
        self._w += "    def __rmul__(self,o): return self.__mul__(o)"
        self._w += "    @property"
        self._w += "    def T(self): return Matrix([[self.data[i][j] for i in range(self.rows)] for j in range(self.cols)])"
        self._w += "    def __getitem__(self,i): return self.data[i]"
        self._w += "    def __len__(self): return self.rows"
        self._w += "    def __repr__(self):"
        self._w += "        rs=['  ['+'  '.join(f'{v:9.4g}' for v in r)+']' for r in self.data]"
        self._w += "        return 'Matrix([\\n'+'\\n'.join(rs)+'\\n])'"
        self._w += "def matrix(*rows): return Matrix(rows)"
        self._w += "def zeros(r,c): return Matrix([[0.0]*c for _ in range(r)])"
        self._w += "def ones(r,c): return Matrix([[1.0]*c for _ in range(r)])"
        self._w += "def eye(n): m=zeros(n,n); [m.data[i].__setitem__(i,1.0) for i in range(n)]; return m"
        self._w += "def mat_transpose(m): return m.T"
        self._w += "def mat_shape(m): return [m.rows, m.cols]"
        self._w += "def mat_trace(m): return sum(m.data[i][i] for i in range(min(m.rows,m.cols)))"
        self._w += "def mat_norm(m): return (sum(v*v for r in m.data for v in r))**0.5"
        self._w += "def mat_row(m,i): return m.data[i]"
        self._w += "def mat_col(m,j): return [m.data[i][j] for i in range(m.rows)]"
        self._w += "def mat_to_list(m): return [list(r) for r in m.data]"
        self._w += "def mat_from_list(l): return Matrix(l)"
        self._w += "def mat_mul(a,b): return a*b"
        self._w += "def mat_det(m):"
        self._w += "    n=m.rows"
        self._w += "    if n!=m.cols: raise ValueError('det requires square matrix')"
        self._w += "    lu=[list(r) for r in m.data]; sd=1"
        self._w += "    for c in range(n):"
        self._w += "        pv=max(range(c,n),key=lambda r2:abs(lu[r2][c]))"
        self._w += "        if pv!=c: lu[c],lu[pv]=lu[pv],lu[c]; sd=-sd"
        self._w += "        if abs(lu[c][c])<1e-12: return 0.0"
        self._w += "        for r in range(c+1,n):"
        self._w += "            f=lu[r][c]/lu[c][c]"
        self._w += "            for k in range(c,n): lu[r][k]-=f*lu[c][k]"
        self._w += "    return sd*_functools2.reduce(lambda a,b2:a*b2,[lu[i][i] for i in range(n)],1.0)"
        self._w += "def mat_inv(m):"
        self._w += "    n=m.rows"
        self._w += "    if n!=m.cols: raise ValueError('inv requires square matrix')"
        self._w += "    aug=[list(m.data[i])+[1.0 if i==j else 0.0 for j in range(n)] for i in range(n)]"
        self._w += "    for c in range(n):"
        self._w += "        pv=max(range(c,n),key=lambda r2:abs(aug[r2][c]))"
        self._w += "        aug[c],aug[pv]=aug[pv],aug[c]"
        self._w += "        p=aug[c][c]"
        self._w += "        if abs(p)<1e-12: raise ValueError('matrix is singular')"
        self._w += "        aug[c]=[x/p for x in aug[c]]"
        self._w += "        for r in range(n):"
        self._w += "            if r!=c:"
        self._w += "                f2=aug[r][c]"
        self._w += "                aug[r]=[aug[r][k]-f2*aug[c][k] for k in range(2*n)]"
        self._w += "    return Matrix([r[n:] for r in aug])"
        self._w += ""
        self._w += "# ── Statistics ───────────────────────────────────────────────"
        self._w += "def mean(lst): return _builtins.sum(lst)/_builtins.len(lst) if lst else 0.0"
        self._w += "def variance(lst):"
        self._w += "    if _builtins.len(lst)<2: return 0.0"
        self._w += "    mv=mean(lst); return _builtins.sum((x-mv)**2 for x in lst)/_builtins.len(lst)"
        self._w += "def std_dev(lst): return variance(lst)**0.5"
        self._w += "def std_err(lst): n=_builtins.len(lst); return std_dev(lst)/(n**0.5) if n else 0.0"
        self._w += "def median(lst):"
        self._w += "    if not lst: return 0.0"
        self._w += "    s=_builtins.sorted(lst); n=_builtins.len(s)"
        self._w += "    return (s[n//2]+s[(n-1)//2])/2.0"
        self._w += "def mode(lst):"
        self._w += "    if not lst: return None"
        self._w += "    c={}"
        self._w += "    for x in lst: c[x]=c.get(x,0)+1"
        self._w += "    return _builtins.max(c,key=lambda k:c[k])"
        self._w += "def percentile(lst,p):"
        self._w += "    if not lst: return 0.0"
        self._w += "    s=_builtins.sorted(lst); idx=(p/100.0)*(_builtins.len(s)-1)"
        self._w += "    lo,hi=int(idx),_builtins.min(int(idx)+1,_builtins.len(s)-1)"
        self._w += "    return s[lo]+(s[hi]-s[lo])*(idx-lo)"
        self._w += "def covariance(xs,ys):"
        self._w += "    n=_builtins.len(xs)"
        self._w += "    if n!=_builtins.len(ys): raise ValueError('covariance: lists must match')"
        self._w += "    if n<2: return 0.0"
        self._w += "    mx,my=mean(xs),mean(ys)"
        self._w += "    return _builtins.sum((xs[i]-mx)*(ys[i]-my) for i in range(n))/n"
        self._w += "def correlation(xs,ys):"
        self._w += "    sx,sy=std_dev(xs),std_dev(ys)"
        self._w += "    return 0.0 if sx<1e-12 or sy<1e-12 else covariance(xs,ys)/(sx*sy)"
        self._w += "def normalize(lst):"
        self._w += "    lo,hi=_builtins.min(lst),_builtins.max(lst); rng=hi-lo"
        self._w += "    return [0.0]*_builtins.len(lst) if rng<1e-12 else [(x-lo)/rng for x in lst]"
        self._w += "def zscore(lst):"
        self._w += "    mz,sz=mean(lst),std_dev(lst)"
        self._w += "    return [0.0]*_builtins.len(lst) if sz<1e-12 else [(x-mz)/sz for x in lst]"
        self._w += "def histogram(lst,bins=10):"
        self._w += "    if not lst: return [],[]"
        self._w += "    lo,hi=_builtins.min(lst),_builtins.max(lst); w=(hi-lo)/bins or 1.0"
        self._w += "    counts=[0]*bins; edges=[lo+i*w for i in range(bins+1)]"
        self._w += "    for x in lst: counts[_builtins.min(int((x-lo)/w),bins-1)]+=1"
        self._w += "    return counts,edges"
        self._w += ""
        self._w += "# ── Numerics ─────────────────────────────────────────────────"
        self._w += "def newton(f,df,x0,tol=1e-9,imax=500):"
        self._w += "    x=float(x0)"
        self._w += "    for _ in range(imax):"
        self._w += "        fx=f(x); dx=df(x)"
        self._w += "        if abs(dx)<1e-15: break"
        self._w += "        x-=fx/dx"
        self._w += "        if abs(fx)<tol: break"
        self._w += "    return x"
        self._w += "def bisect(f,a,b,tol=1e-9,imax=1000):"
        self._w += "    a,b=float(a),float(b)"
        self._w += "    for _ in range(imax):"
        self._w += "        m=(a+b)/2; fm=f(m)"
        self._w += "        if abs(fm)<tol or (b-a)/2<tol: return m"
        self._w += "        if f(a)*fm<0: b=m"
        self._w += "        else: a=m"
        self._w += "    return (a+b)/2"
        self._w += "def trapz(f,a,b,n=1000):"
        self._w += "    h=(b-a)/n; s=f(a)+f(b)"
        self._w += "    for i in range(1,n): s+=2*f(a+i*h)"
        self._w += "    return s*h/2"
        self._w += "def ndiff(f,x,h=1e-7): return (f(x+h)-f(x-h))/(2*h)"
        self._w += ""
        self._w += "# ── Crypto / hashing ─────────────────────────────────────────"
        self._w += "def sha256(s): return _hl.sha256(s.encode()).hexdigest()"
        self._w += "def sha512(s): return _hl.sha512(s.encode()).hexdigest()"
        self._w += "def md5(s): return _hl.md5(s.encode()).hexdigest()"
        self._w += "def hmac_sha256(k,m): return _hmac.new(k.encode(),m.encode(),_hl.sha256).hexdigest()"
        self._w += "def b64_encode(s): return _b64.b64encode(s.encode()).decode()"
        self._w += "def b64_decode(s): return _b64.b64decode(s.encode()).decode()"
        self._w += "def uuid4(): return str(_uuid2.uuid4())"
        self._w += "def uuid_ns(name): return str(_uuid2.uuid5(_uuid2.NAMESPACE_DNS, name))"
        self._w += ""
        # ── Advanced Linear Algebra ──────────────────────────────────────────
        self._w += "# ── Advanced Linear Algebra ─────────────────────────────────"
        self._w += "def mat_solve(A, b):"
        self._w += "    n = A.rows; aug = [list(A.data[i]) + [b.data[i][0] if isinstance(b, Matrix) else b[i]] for i in range(n)]"
        self._w += "    for c in range(n):"
        self._w += "        pv = max(range(c, n), key=lambda r: abs(aug[r][c]))"
        self._w += "        aug[c], aug[pv] = aug[pv], aug[c]"
        self._w += "        if abs(aug[c][c]) < 1e-12: raise ValueError('singular matrix')"
        self._w += "        for r in range(n):"
        self._w += "            if r != c:"
        self._w += "                f = aug[r][c] / aug[c][c]"
        self._w += "                aug[r] = [aug[r][k] - f * aug[c][k] for k in range(n + 1)]"
        self._w += "    return [aug[i][n] / aug[i][i] for i in range(n)]"
        self._w += "def mat_eigenvalues(m, iters=100):"
        self._w += "    n = m.rows; A = [list(r) for r in m.data]"
        self._w += "    for _ in range(iters):"
        self._w += "        Q = [[0.0]*n for _ in range(n)]; R = [[0.0]*n for _ in range(n)]"
        self._w += "        for j in range(n):"
        self._w += "            v = [A[i][j] for i in range(n)]"
        self._w += "            for i2 in range(j):"
        self._w += "                R[i2][j] = sum(Q[k][i2]*v[k] for k in range(n))"
        self._w += "                v = [v[k] - R[i2][j]*Q[k][i2] for k in range(n)]"
        self._w += "            norm = sum(x*x for x in v)**0.5"
        self._w += "            R[j][j] = norm"
        self._w += "            Q_col = [x/norm if norm > 1e-15 else 0 for x in v]"
        self._w += "            for k2 in range(n): Q[k2][j] = Q_col[k2]"
        self._w += "        A = [[sum(R[i3][k3]*Q[k3][j3] for k3 in range(n)) for j3 in range(n)] for i3 in range(n)]"
        self._w += "    return [A[i4][i4] for i4 in range(n)]"
        self._w += "def mat_rank(m):"
        self._w += "    rows = [list(r) for r in m.data]; n, mc = m.rows, m.cols; rank = 0"
        self._w += "    for c in range(mc):"
        self._w += "        piv = None"
        self._w += "        for r in range(rank, n):"
        self._w += "            if abs(rows[r][c]) > 1e-12: piv = r; break"
        self._w += "        if piv is None: continue"
        self._w += "        rows[rank], rows[piv] = rows[piv], rows[rank]"
        self._w += "        scale = rows[rank][c]"
        self._w += "        rows[rank] = [x/scale for x in rows[rank]]"
        self._w += "        for r2 in range(n):"
        self._w += "            if r2 != rank and abs(rows[r2][c]) > 1e-12:"
        self._w += "                f = rows[r2][c]"
        self._w += "                rows[r2] = [rows[r2][k] - f*rows[rank][k] for k in range(mc)]"
        self._w += "        rank += 1"
        self._w += "    return rank"
        self._w += "def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]"
        self._w += "def dot(a, b): return sum(x*y for x,y in zip(a,b))"
        self._w += "def vec_norm(v): return sum(x*x for x in v)**0.5"
        self._w += "def vec_normalize(v):"
        self._w += "    n = vec_norm(v)"
        self._w += "    return [x/n for x in v] if n > 1e-15 else v"
        self._w += ""
        # ── Advanced Calculus / Numerics ──────────────────────────────────────
        self._w += "# ── Advanced Calculus / Numerics ─────────────────────────────"
        self._w += "def simpson(f, a, b, n=1000):"
        self._w += "    if n % 2: n += 1"
        self._w += "    h = (b - a) / n; s = f(a) + f(b)"
        self._w += "    for i in range(1, n):"
        self._w += "        s += (4 if i % 2 else 2) * f(a + i * h)"
        self._w += "    return s * h / 3"
        self._w += "def rk4(f, y0, t0, t1, steps=1000):"
        self._w += "    h = (t1 - t0) / steps; t = t0; y = y0; pts = [(t, y)]"
        self._w += "    for _ in range(steps):"
        self._w += "        k1 = h * f(t, y); k2 = h * f(t + h/2, y + k1/2)"
        self._w += "        k3 = h * f(t + h/2, y + k2/2); k4 = h * f(t + h, y + k3)"
        self._w += "        y += (k1 + 2*k2 + 2*k3 + k4) / 6; t += h; pts.append((t, y))"
        self._w += "    return pts"
        self._w += "def gradient(f, x, h=1e-7):"
        self._w += "    if isinstance(x, (int, float)): return ndiff(f, x, h)"
        self._w += "    grad = []"
        self._w += "    for i in range(len(x)):"
        self._w += "        xp = list(x); xm = list(x); xp[i] += h; xm[i] -= h"
        self._w += "        grad.append((f(xp) - f(xm)) / (2 * h))"
        self._w += "    return grad"
        self._w += "def jacobian(fs, x, h=1e-7): return Matrix([gradient(fi, x, h) for fi in fs])"
        self._w += "def linspace(a, b, n=50): return [a + (b-a)*i/(n-1) for i in range(n)]"
        self._w += "def logspace(a, b, n=50): return [10**(a + (b-a)*i/(n-1)) for i in range(n)]"
        self._w += "def arange(start, stop, step=1.0):"
        self._w += "    r = []; v = start"
        self._w += "    while v < stop: r.append(v); v += step"
        self._w += "    return r"
        self._w += "def interp(x, xp, fp):"
        self._w += "    if x <= xp[0]: return fp[0]"
        self._w += "    if x >= xp[-1]: return fp[-1]"
        self._w += "    for i in range(len(xp)-1):"
        self._w += "        if xp[i] <= x <= xp[i+1]:"
        self._w += "            t = (x - xp[i]) / (xp[i+1] - xp[i])"
        self._w += "            return fp[i] + t * (fp[i+1] - fp[i])"
        self._w += "    return fp[-1]"
        self._w += "def polyfit(xs, ys, deg=1):"
        self._w += "    n = len(xs); A = Matrix([[x**p for p in range(deg+1)] for x in xs])"
        self._w += "    At = A.T; AtA = At * A; Aty = At * Matrix([[y] for y in ys])"
        self._w += "    return mat_solve(AtA, Aty)"
        self._w += "def polyval(coeffs, x): return sum(c * x**i for i, c in enumerate(coeffs))"
        self._w += ""
        # ── FFT ──────────────────────────────────────────────────────────────
        self._w += "# ── FFT (Cooley-Tukey) ──────────────────────────────────────"
        self._w += "def fft(x):"
        self._w += "    N = len(x)"
        self._w += "    if N <= 1: return x"
        self._w += "    if N % 2: raise ValueError('FFT requires power-of-2 length')"
        self._w += "    even = fft(x[0::2]); odd = fft(x[1::2])"
        self._w += "    T = [_cmath.exp(-2j * _cmath.pi * k / N) * odd[k] for k in range(N//2)]"
        self._w += "    return [even[k] + T[k] for k in range(N//2)] + [even[k] - T[k] for k in range(N//2)]"
        self._w += "def ifft(X):"
        self._w += "    N = len(X)"
        self._w += "    conj_X = [x.conjugate() if isinstance(x, complex) else complex(x) for x in X]"
        self._w += "    result = fft(conj_X)"
        self._w += "    return [x.conjugate() / N for x in result]"
        self._w += ""
        # ── Signal Processing ────────────────────────────────────────────────
        self._w += "# ── Signal Processing ───────────────────────────────────────"
        self._w += "def convolve(a, b):"
        self._w += "    na, nb = len(a), len(b); out = [0.0]*(na+nb-1)"
        self._w += "    for i in range(na):"
        self._w += "        for j in range(nb): out[i+j] += a[i]*b[j]"
        self._w += "    return out"
        self._w += "def moving_avg(data, window):"
        self._w += "    return [sum(data[max(0,i-window+1):i+1])/min(i+1,window) for i in range(len(data))]"
        self._w += "def ewma(data, alpha=0.3):"
        self._w += "    out = [data[0]]"
        self._w += "    for x in data[1:]: out.append(alpha*x + (1-alpha)*out[-1])"
        self._w += "    return out"
        self._w += ""
        # ── Optimization ─────────────────────────────────────────────────────
        self._w += "# ── Optimization ────────────────────────────────────────────"
        self._w += "def gradient_descent(f, x0, lr=0.01, iters=1000, h=1e-7):"
        self._w += "    x = list(x0) if isinstance(x0, (list, tuple)) else [x0]"
        self._w += "    scalar = not isinstance(x0, (list, tuple))"
        self._w += "    for _ in range(iters):"
        self._w += "        g = gradient(f, x[0] if scalar else x, h)"
        self._w += "        if scalar: x = [x[0] - lr * g]"
        self._w += "        else: x = [xi - lr * gi for xi, gi in zip(x, g)]"
        self._w += "    return x[0] if scalar else x"
        self._w += "def golden_section(f, a, b, tol=1e-9):"
        self._w += "    phi = (1 + 5**0.5) / 2; rp = 1 / phi"
        self._w += "    c = b - rp * (b - a); d = a + rp * (b - a)"
        self._w += "    while abs(b - a) > tol:"
        self._w += "        if f(c) < f(d): b = d"
        self._w += "        else: a = c"
        self._w += "        c = b - rp * (b - a); d = a + rp * (b - a)"
        self._w += "    return (a + b) / 2"
        self._w += ""
        # ── Advanced Crypto ──────────────────────────────────────────────────
        self._w += "# ── Advanced Crypto ─────────────────────────────────────────"
        self._w += "import os as _os, struct as _struct, secrets as _secrets"
        self._w += "def blake2b(s, digest_size=32): return _hl.blake2b(s.encode(), digest_size=digest_size).hexdigest()"
        self._w += "def blake2s(s, digest_size=16): return _hl.blake2s(s.encode(), digest_size=digest_size).hexdigest()"
        self._w += "def sha3_256(s): return _hl.sha3_256(s.encode()).hexdigest()"
        self._w += "def sha3_512(s): return _hl.sha3_512(s.encode()).hexdigest()"
        self._w += "def pbkdf2(password, salt, iterations=100000, dk_len=32):"
        self._w += "    return _hl.pbkdf2_hmac('sha256', password.encode(), salt.encode(), iterations, dklen=dk_len).hex()"
        self._w += "def random_bytes(n): return _secrets.token_bytes(n)"
        self._w += "def random_hex(n): return _secrets.token_hex(n)"
        self._w += "def random_urlsafe(n): return _secrets.token_urlsafe(n)"
        self._w += "def constant_time_compare(a, b): return _hmac.compare_digest(a, b)"
        self._w += "def hex_encode(data): return data.hex() if isinstance(data, bytes) else data.encode().hex()"
        self._w += "def hex_decode(s): return bytes.fromhex(s)"
        # ── Helpers the .ltl stdlib modules already call ─────────────────────
        # These names appear in stdlib/*.ltl but nothing defined them, so any
        # program importing those modules died with NameError at runtime.
        self._w += "def char_at(s, i): return s[i]"
        self._w += "def bytes_of(s): return list(s.encode('utf-8')) if isinstance(s, str) else list(s)"
        self._w += "def str_of_bytes(b): return bytes(b).decode('utf-8', errors='replace')"
        self._w += "def index_of(s, sub):"
        self._w += "    if isinstance(s, str): return s.find(sub)"
        self._w += "    return s.index(sub) if sub in s else -1"
        self._w += "import re as _re_mod"
        self._w += "def _ltl_regex_result(m):"
        self._w += "    if m is None: return {'matched': False, 'groups': [], 'named_groups': {}, 'start': -1, 'end': -1}"
        self._w += "    return {'matched': True, 'groups': list(m.groups()), 'named_groups': m.groupdict(),"
        self._w += "            'start': m.start(), 'end': m.end()}"
        self._w += "def regex_match(p, t): return _ltl_regex_result(_re_mod.search(p, t))"
        self._w += "def regex_match_all(p, t): return [_ltl_regex_result(m) for m in _re_mod.finditer(p, t)]"
        self._w += "def regex_replace(p, t, r): return _re_mod.sub(p, r, t, count=1)"
        self._w += "def regex_replace_all(p, t, r): return _re_mod.sub(p, r, t)"
        self._w += "def regex_split(p, t): return _re_mod.split(p, t)"
        self._w += "import json as _json_mod"
        self._w += "def json_parse(s): return _json_mod.loads(s)"
        self._w += "def json_encode(v): return _json_mod.dumps(v, separators=(',', ':'), ensure_ascii=False)"
        self._w += "json_stringify = json_encode"
        # ── Process I/O for CLI programs: argv, stdin lines, raw bytes ──────
        # Text is UTF-8 regardless of console code page; undecodable input
        # bytes become U+FFFD instead of raising.
        self._w += "def args(): return list(_sys.argv[1:])"
        self._w += "def stdin_read_line():"
        self._w += "    _l = _sys.stdin.buffer.readline()"
        self._w += "    if not _l: return None"
        self._w += "    _l = _l.decode('utf-8', errors='replace')"
        self._w += "    if _l.endswith('\\n'): _l = _l[:-1]"
        self._w += "    return _l[:-1] if _l.endswith('\\r') else _l"
        self._w += "def stdout_write_bytes(b): _sys.stdout.flush(); _sys.stdout.buffer.write(bytes(b)); _sys.stdout.buffer.flush()"
        self._w += "def stdout_write(s): stdout_write_bytes(s.encode('utf-8'))"
        self._w += "def eprintln(*a):"
        self._w += "    _sys.stderr.flush()"
        self._w += "    _sys.stderr.buffer.write((' '.join(str(x) for x in a) + '\\n').encode('utf-8'))"
        self._w += "    _sys.stderr.buffer.flush()"
        self._w += "def read_bytes(path):"
        self._w += "    with open(path, 'rb') as _f: return list(_f.read())"
        self._w += "def write_bytes(path, b):"
        self._w += "    with open(path, 'wb') as _f: _f.write(bytes(b))"
        self._w += "def process_exit(code): _sys.exit(code)"
        self._w += "def unix_time(): return _time.time()"
        # Loader used by visit_ImportStmt for `import <stdlib module>`: the
        # module's transpiled Python is embedded in the output and executed
        # into a fresh namespace, so the program stays one self-contained file.
        self._w += "import types as _types_mod"
        self._w += "def _ltl_load_module(name, src):"
        self._w += "    _m = _types_mod.ModuleType(name)"
        self._w += "    exec(compile(src, '<stdlib/' + name + '.ltl>', 'exec'), _m.__dict__)"
        self._w += "    return _m"
        self._w += "try:"
        self._w += "    from cryptography.fernet import Fernet as _Fernet"
        self._w += "    def fernet_keygen(): return _Fernet.generate_key().decode()"
        self._w += "    def fernet_encrypt(key, plaintext): return _Fernet(key.encode()).encrypt(plaintext.encode()).decode()"
        self._w += "    def fernet_decrypt(key, token): return _Fernet(key.encode()).decrypt(token.encode()).decode()"
        self._w += "    _HAS_CRYPTO = True"
        self._w += "except ImportError:"
        self._w += "    def fernet_keygen(): raise RuntimeError('pip install cryptography for fernet')"
        self._w += "    def fernet_encrypt(k,p): raise RuntimeError('pip install cryptography for fernet')"
        self._w += "    def fernet_decrypt(k,t): raise RuntimeError('pip install cryptography for fernet')"
        self._w += "    _HAS_CRYPTO = False"
        self._w += ""
        # ── Probability & Distributions ──────────────────────────────────────
        self._w += "# ── Probability & Distributions ─────────────────────────────"
        self._w += "import random as _random_mod"
        self._w += "def random_float(): return _random_mod.random()"
        self._w += "def random_int(a, b): return _random_mod.randint(a, b)"
        self._w += "def random_choice(lst): return _random_mod.choice(lst)"
        self._w += "def random_shuffle(lst): l2 = list(lst); _random_mod.shuffle(l2); return l2"
        self._w += "def random_sample(lst, k): return _random_mod.sample(lst, k)"
        self._w += "def random_gauss(mu=0.0, sigma=1.0): return _random_mod.gauss(mu, sigma)"
        self._w += "def random_uniform(a, b): return _random_mod.uniform(a, b)"
        self._w += "def random_seed(s): _random_mod.seed(s)"
        self._w += "def factorial(n):"
        self._w += "    r = 1"
        self._w += "    for i in range(2, n+1): r *= i"
        self._w += "    return r"
        self._w += "def comb(n, k): return factorial(n) // (factorial(k) * factorial(n-k)) if 0<=k<=n else 0"
        self._w += "def perm(n, k): return factorial(n) // factorial(n-k) if 0<=k<=n else 0"
        self._w += ""
        # ── Functional Programming Utilities ─────────────────────────────────
        self._w += "# ── Functional Programming ──────────────────────────────────"
        self._w += "def compose(*fns):"
        self._w += "    def _c(x):"
        self._w += "        for f in reversed(fns): x = f(x)"
        self._w += "        return x"
        self._w += "    return _c"
        self._w += "def pipe(x, *fns):"
        self._w += "    for f in fns: x = f(x)"
        self._w += "    return x"
        self._w += "def curry(f):"
        self._w += "    import inspect as _insp"
        self._w += "    n = len(_insp.signature(f).parameters)"
        self._w += "    def _c(*args):"
        self._w += "        if len(args) >= n: return f(*args)"
        self._w += "        return lambda *more: _c(*args, *more)"
        self._w += "    return _c"
        self._w += "def memoize(f):"
        self._w += "    cache = {}"
        self._w += "    def _m(*args):"
        self._w += "        if args not in cache: cache[args] = f(*args)"
        self._w += "        return cache[args]"
        self._w += "    return _m"
        self._w += "def tap(x, f): f(x); return x"
        self._w += "def identity(x): return x"
        self._w += "def constantly(v): return lambda *_: v"
        self._w += ""
        # @memo decorator shim
        self._w += "# ── Decorator shims ─────────────────────────────────────"
        self._w += "def memo(fn): return _functools.lru_cache(maxsize=None)(fn)"
        self._w += "def typed(fn):"
        self._w += "    import inspect as _inspect"
        self._w += "    hints = _inspect.get_annotations(fn, eval_str=True)"
        self._w += "    @_functools.wraps(fn)"
        self._w += "    def _wrapper(*args, **kwargs):"
        self._w += "        params = list(_inspect.signature(fn).parameters.keys())"
        self._w += "        for i, (k, v) in enumerate(list(zip(params, args)) + list(kwargs.items())):"
        self._w += "            if k in hints and not isinstance(v, hints[k]):"
        self._w += "                raise TypeError(f'argument {k!r} must be {hints[k].__name__}, got {type(v).__name__}')"
        self._w += "        return fn(*args, **kwargs)"
        self._w += "    return _wrapper"
        self._w += "_LATERALUS_TESTS: list = []"
        self._w += "def test(fn):"
        self._w += "    _LATERALUS_TESTS.append(fn); return fn"
        # v3.2 — @law decorator: first-class executable specifications.
        # Laws are property tests; the function returns bool and is auto-run by
        # `lateralus verify`. Each law registers its parameter type spec so the
        # harness can generate random inputs without per-type fixtures.
        self._w += "_LATERALUS_LAWS: list = []"
        self._w += "def law(*args, **kwargs):"
        self._w += "    if len(args) == 1 and callable(args[0]) and not kwargs:"
        self._w += "        fn = args[0]; _LATERALUS_LAWS.append(fn); fn._is_law = True; return fn"
        self._w += "    def _wrap(fn):"
        self._w += "        _LATERALUS_LAWS.append(fn); fn._is_law = True"
        self._w += "        for _k, _v in kwargs.items(): setattr(fn, '_law_' + _k, _v)"
        self._w += "        return fn"
        self._w += "    return _wrap"
        # Struct registry — used by @law runner for auto-generating struct values
        self._w += "_LATERALUS_STRUCTS: dict = {}"
        # assume(pred) — if pred is False inside a @law, the trial is silently
        # discarded instead of counted as a failure.
        self._w += "class _AssumptionFailed(Exception): pass"
        self._w += "def assume(pred):"
        self._w += "    if not pred: raise _AssumptionFailed()"
        self._w += ""
        # EventBus for emit
        self._w += "# ── EventBus (for emit) ─────────────────────────────────"
        self._w += "class _EventBus:"
        self._w += "    def __init__(self): self._subs = {}"
        self._w += "    def on(self, event, handler): self._subs.setdefault(event, []).append(handler)"
        self._w += "    def emit(self, event, *args):"
        self._w += "        for h in self._subs.get(event, []): h(*args)"
        self._w += "_bus = _EventBus()"
        self._w += ""
        # Lazy polyglot manager — only initialised on first foreign call
        self._w += "def _get_polyglot():"
        self._w += "    try:"
        self._w += "        from lateralus.polyglot import get_polyglot as _gpg"
        self._w += "        return _gpg()"
        self._w += "    except ImportError:"
        self._w += "        raise RuntimeError("
        self._w += "            'lateralus.polyglot not found — '"
        self._w += "            'install the lateralus package or add it to PYTHONPATH')"
        self._w += ""

        program.accept(self)
        return self._w.getvalue()

    # ── top level ─────────────────────────────────────────────────────────────

    def visit_Program(self, node: Program):
        for imp in node.imports:
            imp.accept(self)
        has_main = False
        for stmt in node.body:
            # Flush any hoisted block-lambdas before the statement that uses them
            self._flush_hoisted_lambdas()
            stmt.accept(self)
            self._flush_hoisted_lambdas()
            # Track whether a top-level main() function was declared
            if isinstance(stmt, FnDecl) and stmt.name == "main":
                has_main = True
        # Auto-invoke main() if defined but not explicitly called at module level
        if has_main and not any(
            isinstance(s, ExprStmt) and isinstance(s.expr, CallExpr)
            and isinstance(s.expr.callee, Ident) and s.expr.callee.name == "main"
            for s in node.body
        ):
            self._w += "main()"

    def _flush_hoisted_lambdas(self):
        """Emit any block-lambda functions that were hoisted during expression codegen."""
        while self._hoisted_lambdas:
            fn_code = self._hoisted_lambdas.pop(0)
            for line in fn_code.split("\n"):
                self._w += line
            self._w += ""

    def visit_ImportStmt(self, node: ImportStmt):
        alias = node.alias or node.path.replace(".", "_")
        # Map known ltl stdlib paths to Python equivalents
        # stdlib.* paths are handled by the preamble shims — no import needed
        _alias_map = {
            "io":               "_io",
            "stdlib.io":        "_io",
            "math":             "_math",
            "stdlib.math":      "_math",
            "strings":          "_builtins",   # string funcs are in preamble
            "stdlib.strings":   "_builtins",
            "collections":      "_builtins",
            "stdlib.collections": "_builtins",
            "time":             "_time",
            "stdlib.time":      "_time",
            "random":           "__import__('random')",
            "stdlib.random":    "__import__('random')",
            "polyglot":         "lateralus.polyglot",
            # Lateralus package stdlib modules
            "science":          "lateralus_lang.science",
            "algorithms":       "lateralus_lang.algorithms",
            "data":             "lateralus_lang.data",
            "crypto":           "lateralus_lang.crypto_engine",
        }
        if node.path in _alias_map:
            target = _alias_map[node.path]
            if target.startswith("__import__"):
                self._w += f"{alias} = {target}"
            elif target.startswith("lateralus_lang."):
                # Try to import the lateralus_lang sub-module; silently skip if missing
                mod_path = target
                self._w += "try:"
                with self._w.indent():
                    self._w += f"import {mod_path} as {alias}"
                self._w += "except ImportError:"
                with self._w.indent():
                    self._w += f"{alias} = None  # stdlib module '{node.path}' not available"
            else:
                self._w += f"{alias} = {target}"
            return
        # A Lateralus stdlib module (stdlib/<name>.ltl), spelled either as
        # `import <name>` or `import stdlib.<name>`: embed its transpiled
        # source so `logfmt.parse(...)` works and the output stays a single
        # self-contained file. `from stdlib.<name> import f, g` binds the
        # named functions directly instead of the module object.
        short = node.path[7:] if node.path.startswith("stdlib.") else node.path
        if "." not in short:
            mod_src = _transpile_stdlib_module(short)
            if mod_src is not None:
                mod_alias = node.alias or short
                self._w += (f"{mod_alias} = _ltl_load_module({short!r}, "
                            f"{mod_src!r})")
                for item in (node.items or []):
                    self._w += f"{item} = {mod_alias}.{item}"
                return
        # For from-imports of stdlib, emit a comment — symbols already in preamble
        if any(node.path.startswith(p) for p in ("stdlib.",)):
            self._w += f"# stdlib '{node.path}' resolved via preamble shims"
            return
        py_path = node.path.replace(".", ".")
        self._w += f"import {py_path} as {alias}"

    # ── declarations ──────────────────────────────────────────────────────────

    def visit_FnDecl(self, node: FnDecl):
        # ── v1.7 @cfg conditional compilation ─────────────────────────────────
        if self._cfg_stripped(node.decorators):
            return  # cfg condition not met — skip this declaration

        # ── @foreign decorator shorthand ──────────────────────────────────────
        foreign_lang = self._get_foreign_lang(node.decorators)
        if foreign_lang is not None:
            self._emit_foreign_fn(node, foreign_lang)
            return

        # Emit decorators (skip @inline which is a no-op)
        for d in (node.decorators or []):
            rendered = self._render_decorator(d)
            if rendered and not rendered.startswith("#"):
                self._w += rendered

        params = self._render_params(node.params)
        kw = "async def" if node.is_async else "def"
        self._w += f"{kw} {node.name}({params}):"
        if node.body and node.body.stmts:
            with self._w.indent():
                self._emit_fn_body(node.body)
        else:
            with self._w.indent():
                self._w += "pass"
        self._w += ""

        # v3.2 — @law registration: stash the full type spec (with generics
        # intact, unlike Python annotations which flatten `list[int]` → `list`)
        # so the law runner can generate random inputs.
        if any(d.name == "law" for d in (node.decorators or [])):
            spec_parts = []
            for p in node.params:
                tname = self._ltl_type_str(p.type_) if p.type_ else "any"
                spec_parts.append(f"({p.name!r}, {tname!r})")
            self._w += f"{node.name}._law_spec = [{', '.join(spec_parts)}]"
            self._w += ""

    @staticmethod
    def _get_foreign_lang(decorators) -> Optional[str]:
        """Return the language string if any decorator is @foreign(\"lang\")."""
        for d in (decorators or []):
            if d.name == "foreign" and d.args:
                first = d.args[0]
                if isinstance(first, Literal) and first.kind == "str":
                    return first.value
        return None

    def _cfg_stripped(self, decorators) -> bool:
        """Check if any @cfg decorator evaluates to False (item should be stripped).

        Returns True if the item should be skipped (cfg condition not met).
        """
        cfg_ctx = getattr(self, '_cfg_context', None)
        for d in (decorators or []):
            if d.name == "cfg" and len(d.args) >= 2:
                key_arg = d.args[0]
                val_arg = d.args[1]
                key = key_arg.name if isinstance(key_arg, Ident) else str(getattr(key_arg, 'value', key_arg))
                val = val_arg.value if isinstance(val_arg, Literal) else str(val_arg)
                if cfg_ctx:
                    if not cfg_ctx.evaluate(key, val):
                        return True
                # Without a cfg_context, keep everything (default: include)
        return False

    def _emit_foreign_fn(self, node: FnDecl, lang: str) -> None:
        """Emit a Python function that delegates its body to a polyglot runtime."""
        # Extract source: body must be a single string-literal ExprStmt
        source = ""
        if node.body and node.body.stmts:
            first = node.body.stmts[0]
            if isinstance(first, ExprStmt) and isinstance(first.expr, Literal):
                source = first.expr.value
        params_str = self._render_params(node.params)
        kw = "async def" if node.is_async else "def"
        self._w += f"{kw} {node.name}({params_str}):"
        with self._w.indent():
            # Build the params dict from function parameter names
            param_names = [p.name for p in node.params]
            if param_names:
                kv = ", ".join(f'"{n}": {n}' for n in param_names)
                self._w += f"_params = {{{kv}}}"
            else:
                self._w += "_params = {}"
            # Source is a triple-quoted string to handle embedded quotes
            escaped = source.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
            self._w += f'_src = """{escaped}"""'
            self._w += f'_res = _get_polyglot().eval({lang!r}, _src, _params)'
            self._w += "if _res.ok:"
            with self._w.indent():
                self._w += "return _res.data.get('result', _res.data)"
            self._w += "raise RuntimeError(f'foreign {lang!r} call failed: {_res.error}')"
        self._w += ""

    # ── type name mapping for Python annotations ──
    _TYPE_MAP = {
        "fn": "callable",
        "str": "str",
        "int": "int",
        "float": "float",
        "bool": "bool",
        "list": "list",
        "map": "dict",
        "any": "object",
        "void": "None",
    }

    def _py_type(self, name: str) -> str:
        """Map Lateralus type name to valid Python annotation."""
        return self._TYPE_MAP.get(name, name)

    def _ltl_type_str(self, t) -> str:
        """Serialize a Lateralus TypeRef back to its source form, preserving
        generic parameters so the @law runner sees `list[int]` not `list`."""
        if t is None:
            return "any"
        name = getattr(t, "name", None) or "any"
        params = getattr(t, "params", None) or []
        if params:
            inner = ",".join(self._ltl_type_str(p) for p in params)
            base = f"{name}[{inner}]"
        else:
            base = name
        if getattr(t, "nullable", False):
            base += "?"
        return base

    def _render_params(self, params) -> str:
        parts = []
        for p in params:
            s = ("*" if p.vararg else "") + p.name
            if p.type_:
                s += f": {self._py_type(p.type_.name)}"
            if p.default:
                s += f" = {self._expr(p.default)}"
            parts.append(s)
        return ", ".join(parts)

    def _render_lambda_params(self, params) -> str:
        """Render params for lambda expressions — no type annotations allowed in Python."""
        parts = []
        for p in params:
            s = ("*" if p.vararg else "") + p.name
            if p.default:
                s += f" = {self._expr(p.default)}"
            parts.append(s)
        return ", ".join(parts)

    def visit_LetDecl(self, node: LetDecl):
        val = self._expr(node.value) if node.value else "None"
        # Flush hoisted block-lambdas before the variable that uses them
        self._flush_hoisted_lambdas()
        if node.type_:
            self._w += f"{node.name}: {self._py_type(node.type_.name)} = {val}"
        else:
            self._w += f"{node.name} = {val}"

    # ── statements ────────────────────────────────────────────────────────────

    def visit_ReturnStmt(self, node: ReturnStmt):
        val = self._expr(node.value) if node.value else ""
        self._flush_hoisted_lambdas()
        self._w += f"return {val}"

    def visit_BreakStmt(self, node):
        self._w += "break"

    def visit_ContinueStmt(self, node):
        self._w += "continue"

    def visit_BlockStmt(self, node: BlockStmt):
        for stmt in node.stmts:
            stmt.accept(self)

    def visit_ExprStmt(self, node: ExprStmt):
        code = self._expr(node.expr)
        self._flush_hoisted_lambdas()
        self._w += code

    def visit_AssignStmt(self, node: AssignStmt):
        val = self._expr(node.value)
        self._flush_hoisted_lambdas()
        self._w += f"{self._expr(node.target)} {node.op} {val}"

    def visit_IfStmt(self, node: IfStmt):
        self._w += f"if {self._expr(node.condition)}:"
        with self._w.indent():
            node.then_block.accept(self)
        for ec, eb in node.elif_arms:
            self._w += f"elif {self._expr(ec)}:"
            with self._w.indent():
                eb.accept(self)
        if node.else_block:
            self._w += "else:"
            with self._w.indent():
                node.else_block.accept(self)

    def visit_MatchStmt(self, node: MatchStmt):
        if self._use_match:
            self._w += f"match {self._expr(node.subject)}:"
            with self._w.indent():
                for arm in node.arms:
                    pat = self._expr(arm.pattern)
                    guard = f" if {self._expr(arm.guard)}" if arm.guard else ""
                    self._w += f"case {pat}{guard}:"
                    with self._w.indent():
                        if arm.body:
                            arm.body.accept(self)
                        elif arm.value:
                            self._w += f"_result = {self._expr(arm.value)}"
                        else:
                            self._w += "pass"
        else:
            # Fallback for Python < 3.10
            first = True
            for arm in node.arms:
                kw = "if" if first else "elif"
                pat = self._expr(arm.pattern)
                guard = f" and ({self._expr(arm.guard)})" if arm.guard else ""
                self._w += f"{kw} {self._expr(node.subject)} == {pat}{guard}:"
                with self._w.indent():
                    if arm.body:
                        arm.body.accept(self)
                    elif arm.value:
                        self._w += f"_result = {self._expr(arm.value)}"
                    else:
                        self._w += "pass"
                first = False

    def visit_WhileStmt(self, node: WhileStmt):
        self._w += f"while {self._expr(node.condition)}:"
        with self._w.indent():
            node.body.accept(self)

    def visit_LoopStmt(self, node: LoopStmt):
        self._w += "while True:"
        with self._w.indent():
            node.body.accept(self)

    def visit_ForStmt(self, node: ForStmt):
        self._w += f"for {node.var} in {self._expr(node.iter)}:"
        with self._w.indent():
            node.body.accept(self)

    def visit_TryStmt(self, node: TryStmt):
        # Map common Lateralus error type names to Python exception types
        _exc_map = {
            "Error":          "Exception",
            "RuntimeError":   "RuntimeError",
            "ValueError":     "ValueError",
            "TypeError":      "TypeError",
            "IndexError":     "IndexError",
            "KeyError":       "KeyError",
            "IOError":        "IOError",
            "DivisionError":  "ZeroDivisionError",
            "OverflowError":  "OverflowError",
            "NotFoundError":  "FileNotFoundError",
            "AssertionError": "AssertionError",
        }
        self._w += "try:"
        with self._w.indent():
            node.body.accept(self)
        for clause in node.recoveries:
            py_exc = _exc_map.get(clause.error_type, clause.error_type or "Exception") \
                     if clause.error_type else "Exception"
            exc_decl = f"{py_exc} as {clause.binding}" if clause.binding else py_exc
            self._w += f"except {exc_decl}:"
            with self._w.indent():
                clause.body.accept(self)
        if node.ensure:
            self._w += "finally:"
            with self._w.indent():
                node.ensure.accept(self)

    # ── v1.3 statement visitors ────────────────────────────────────────────────

    def visit_ThrowStmt(self, node: ThrowStmt):
        """throw expr  →  raise <expr>"""
        val = self._expr(node.value)
        # If the thrown value looks like a call to an Error constructor, map it
        self._w += f"raise {val}"

    def visit_EmitStmt(self, node: EmitStmt):
        """emit event(args)  →  _bus.emit('event', args...)"""
        args = ", ".join(self._expr(a) for a in node.args)
        if args:
            self._w += f"_bus.emit({node.event!r}, {args})"
        else:
            self._w += f"_bus.emit({node.event!r})"

    def visit_MeasureBlock(self, node: MeasureBlock):
        """measure 'label' { body }  →  timed wrapper"""
        label = node.label or "block"
        # Sanitize label to a valid Python identifier
        safe_label = "".join(c if c.isalnum() or c == '_' else '_' for c in label)
        tmp = f"_t_{safe_label}"
        self._w += f"{tmp} = _time.perf_counter()"
        node.body.accept(self)
        self._w += f"_builtins.print(f'[measure] {label}: {{(_time.perf_counter() - {tmp})*1000:.3f}} ms')"


    # ── v1.4 statement visitors ────────────────────────────────────────────────

    def visit_GuardExpr(self, node: GuardExpr):
        """guard condition else { fallback }  →  if not cond: fallback"""
        self._w += f"if not ({self._expr(node.condition)}):"
        with self._w.indent():
            node.else_body.accept(self)

    def visit_PipelineAssign(self, node: PipelineAssign):
        """target |>= expr  →  target = expr(target)"""
        self._w += f"{self._expr(node.target)} = {self._expr(node.value)}"

    # ── v1.5 statement visitors ────────────────────────────────────────────────

    def visit_TypeMatchExpr(self, node: TypeMatchExpr):
        """match subject { Pat(v) => expr, ... }  →  Python match/case or if-chain."""
        subject = self._expr(node.subject)
        if self._use_match:
            self._w += f"match {subject}:"
            with self._w.indent():
                for arm in node.arms:
                    pat = self._render_type_pattern(arm.pattern)
                    guard = f" if {self._expr(arm.guard)}" if arm.guard else ""
                    self._w += f"case {pat}{guard}:"
                    with self._w.indent():
                        if arm.body:
                            arm.body.accept(self)
                        elif arm.value:
                            self._w += self._expr(arm.value)
                        else:
                            self._w += "pass"
        else:
            # Fallback: assign to temp, compare with if-chain
            self._w += f"_tmatch = {subject}"
            first = True
            for arm in node.arms:
                pat = self._render_type_pattern(arm.pattern)
                guard = f" and ({self._expr(arm.guard)})" if arm.guard else ""
                kw = "if" if first else "elif"
                self._w += f"{kw} isinstance(_tmatch, object){guard}:  # pattern: {pat}"
                with self._w.indent():
                    if arm.body:
                        arm.body.accept(self)
                    elif arm.value:
                        self._w += self._expr(arm.value)
                    else:
                        self._w += "pass"
                first = False

    def _render_type_pattern(self, pattern) -> str:
        """Render a v1.5 Pattern node as a Python match/case pattern string."""
        if isinstance(pattern, WildcardPattern):
            return "_"
        if isinstance(pattern, BindingPattern):
            return pattern.name
        if isinstance(pattern, LiteralPattern):
            return self._expr(pattern.value)
        if isinstance(pattern, TypePattern):
            if pattern.fields:
                fields = ", ".join(self._render_type_pattern(f) for f in pattern.fields)
                return f"{pattern.type_name}({fields})"
            return pattern.type_name
        if isinstance(pattern, EnumVariantPattern):
            # Result::Ok(v) → Ok(v), Result::Err(e) → Err(e), Option::Some(v) → Some(v)
            cls = pattern.variant_name
            if pattern.fields:
                fields = ", ".join(self._render_type_pattern(f) for f in pattern.fields)
                return f"{cls}({fields})"
            return cls
        if isinstance(pattern, TuplePattern):
            elements = ", ".join(self._render_type_pattern(e) for e in pattern.elements)
            return f"({elements},)" if len(pattern.elements) != 1 else f"({elements},)"
        if isinstance(pattern, ListPattern):
            parts = [self._render_type_pattern(h) for h in pattern.head]
            if pattern.rest:
                parts.append(f"*{pattern.rest}")
            return f"[{', '.join(parts)}]"
        if isinstance(pattern, OrPattern):
            return f"{self._render_type_pattern(pattern.left)} | {self._render_type_pattern(pattern.right)}"
        # Fallback: render as expression
        return self._expr(pattern)

        # ── v1.1 statement visitors ────────────────────────────────────────────────

    def visit_StructDecl(self, node: StructDecl):
        if self._cfg_stripped(node.decorators):
            return
        derive_traits = self._get_derive_traits(node.decorators)
        for d in node.decorators:
            if d.name != "derive":
                self._w += self._render_decorator(d)
        self._w += "@_dataclass"
        if node.interfaces:
            bases = ", ".join(node.interfaces)
            self._w += f"class {node.name}({bases}):"
        else:
            self._w += f"class {node.name}:"
        with self._w.indent():
            if node.fields:
                for f in node.fields:
                    type_ann = f": {self._py_type(f.type_.name)}" if f.type_ else ""
                    default  = f" = {self._expr(f.default)}" if f.default else ""
                    self._w += f"{f.name}{type_ann}{default}"
            # Inject impl methods collected in the pre-scan
            for method in self._impl_map.get(node.name, []):
                self._w += ""
                self._emit_method(method)
            # v1.8 — @derive auto-generated methods
            if derive_traits:
                self._emit_derive_methods(node, derive_traits)
            if not node.fields and not self._impl_map.get(node.name) and not derive_traits:
                self._w += "pass"
        # Structural generator spec for @law verifier — preserves field names + types
        if node.fields:
            spec_parts = []
            for f in node.fields:
                tname = self._ltl_type_str(f.type_) if f.type_ else "any"
                spec_parts.append(f"({f.name!r}, {tname!r})")
            self._w += f"{node.name}._ltl_struct_spec = [{', '.join(spec_parts)}]"
            self._w += f"_LATERALUS_STRUCTS[{node.name!r}] = {node.name}"
        self._w += ""

    def visit_EnumDecl(self, node: EnumDecl):
        if self._cfg_stripped(node.decorators):
            return
        derive_traits = self._get_derive_traits(node.decorators)
        for d in node.decorators:
            if d.name != "derive":
                self._w += self._render_decorator(d)
        self._w += f"class {node.name}(_Enum):"
        with self._w.indent():
            if node.variants:
                for i, v in enumerate(node.variants):
                    if v.value:
                        self._w += f"{v.name} = {self._expr(v.value)}"
                    elif v.fields:
                        self._w += f"{v.name} = {i + 1}"
                    else:
                        self._w += f"{v.name} = {i + 1}"
            else:
                self._w += "pass"
            # Inject impl block methods collected in the pre-scan
            for method in self._impl_map.get(node.name, []):
                self._w += ""
                self._emit_method(method)
            # All Lateralus enums have a built-in to_str() method
            self._w += ""
            self._w += "def to_str(self):"
            with self._w.indent():
                self._w += "return self.name"
            if derive_traits:
                self._emit_derive_methods(node, derive_traits)
        self._w += ""

    def visit_TypeAlias(self, node: TypeAlias):
        # Skip aliases to primitive/builtin types that don't map to Python names
        _primitives = {'fn', 'int', 'float', 'bool', 'str', 'string', 'list', 'map', 'any', 'void', 'never', 'char', 'byte', 'u8', 'u16', 'u32', 'u64', 'i8', 'i16', 'i32', 'i64', 'f32', 'f64', 'usize', 'isize'}
        target = node.target.name if hasattr(node.target, 'name') else str(node.target)
        if target in _primitives:
            return
        self._w += f"{node.name} = {target}"
        self._w += ""

    def visit_ImplBlock(self, node: ImplBlock):
        # Methods already injected into StructDecl via pre-scan.
        # For impl without a matching struct, patch the class.
        if node.type_name not in self._impl_map:
            return
        # Already emitted alongside the struct — skip standalone emit.

    def visit_InterfaceDecl(self, node: InterfaceDecl):
        bases = ", ".join(node.extends) if node.extends else "_ABC"
        self._w += f"class {node.name}({bases}):"
        with self._w.indent():
            if node.methods:
                for m in node.methods:
                    params = self._render_params(m.params)
                    kw = "async def" if m.is_async else "def"
                    self._w += "@_abstractmethod"
                    self._w += f"{kw} {m.name}({params}):"
                    with self._w.indent():
                        self._w += "..."
            else:
                self._w += "pass"
        self._w += ""

    # ── v1.2: polyglot foreign block ──────────────────────────────────────────

    def visit_ForeignBlock(self, node: ForeignBlock):
        """Emit an inline polyglot call."""
        if node.params:
            kv = ", ".join(f'"{p.name}": {self._expr(p.value)}' for p in node.params)
            params_expr = f"{{{kv}}}"
        else:
            params_expr = "{}"
        escaped = node.source.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
        self._w += f'_foreign_result = _get_polyglot().eval({node.lang!r}, """{escaped}""", {params_expr})'

    def _produces_result(self, stmt) -> bool:
        """True if stmt generates `_result = …` (value-arm match / if-expr etc.)
        and thus needs an implicit `return _result` appended."""
        if isinstance(stmt, MatchStmt):
            return bool(stmt.arms) and all(a.value is not None for a in stmt.arms)
        return False

    def _emit_fn_body(self, body) -> None:
        """Emit a function/method body and append `return _result` if needed."""
        body.accept(self)
        if body.stmts and self._produces_result(body.stmts[-1]):
            self._w += "return _result"

    def _emit_method(self, m: FnDecl) -> None:
        """Emit a function declaration inside a class body."""
        params = self._render_params(m.params)
        kw = "async def" if m.is_async else "def"
        self._w += f"{kw} {m.name}({params}):"
        if m.body and m.body.stmts:
            with self._w.indent():
                self._emit_fn_body(m.body)
        else:
            with self._w.indent():
                self._w += "pass"

    def _render_decorator(self, d: Decorator) -> str:
        # Map Lateralus decorator names to Python equivalents
        _deco_map = {
            "memo":       "memo",
            "typed":      "typed",
            "test":       "test",
            "law":        "law",
            "dataclass":  "_dataclass",
            "abstract":   "_abstractmethod",
            "staticmethod": "staticmethod",
            "classmethod":  "classmethod",
            "property":     "property",
            "deprecated": "_deprecated",   # shim: just a print-on-call wrapper
            "inline":     "",              # no-op in Python
        }
        py_name = _deco_map.get(d.name, d.name)
        if not py_name:
            return f"# @{d.name} (no-op)"
        if d.args or d.kwargs:
            parts = [self._expr(a) for a in d.args]
            parts += [f"{k}={self._expr(v)}" for k, v in d.kwargs]
            return f"@{py_name}({', '.join(parts)})"
        return f"@{py_name}"

    # ── expression emitter ────────────────────────────────────────────────────

    def _expr(self, node: Optional[Node]) -> str:
        if node is None:
            return "None"
        if isinstance(node, Literal):
            if node.kind == "nil":    return "None"
            if node.kind == "bool":   return "True" if node.value else "False"
            if node.kind == "str":    return repr(node.value)
            return repr(node.value)
        if isinstance(node, Ident):
            return node.name
        if isinstance(node, BinOp):
            if node.op == "|>":
                left = self._expr(node.left)
                # If RHS is a CallExpr, inject LHS as first argument (partial application)
                # BUT if the callee is a known impl method, use method-call syntax instead.
                if isinstance(node.right, CallExpr):
                    fn   = self._expr(node.right.callee)
                    rest = [self._expr(a) for a in node.right.args]
                    kw   = [f"{k}={self._expr(v)}" for k, v in node.right.kwargs]
                    # Detect impl methods: use method-call syntax (left.fn(args))
                    fn_name = node.right.callee.name if isinstance(node.right.callee, Ident) else None
                    is_impl_method = fn_name and any(
                        fn_name == m.name
                        for methods in self._impl_map.values()
                        for m in methods
                    )
                    if is_impl_method:
                        args_str = ", ".join(rest + kw)
                        return f"{left}.{fn}({args_str})"
                    all_args = ", ".join([left] + rest + kw)
                    return f"{fn}({all_args})"
                return f"{self._expr(node.right)}({left})"
            if node.op == "|?":
                # Optional pipeline: skip nil/None values
                left = self._expr(node.left)
                tmp = "_opt_val"
                if isinstance(node.right, CallExpr):
                    fn   = self._expr(node.right.callee)
                    rest = [self._expr(a) for a in node.right.args]
                    kw   = [f"{k}={self._expr(v)}" for k, v in node.right.kwargs]
                    all_args = ", ".join([tmp] + rest + kw)
                    return f"(({tmp} := {left}) is not None and {fn}({all_args}) or None)"
                return f"(({tmp} := {left}) is not None and {self._expr(node.right)}({tmp}) or None)"
            py_op = {"&&": "and", "||": "or", "**": "**",
                     "and": "and", "or": "or"}.get(node.op, node.op)
            return f"({self._expr(node.left)} {py_op} {self._expr(node.right)})"
        if isinstance(node, UnaryOp):
            py_op = {"!": "not ", "not": "not ", "-": "-", "~": "~",
                     "typeof": "type(", "sizeof": "len("}.get(node.op, node.op)
            if node.op in ("typeof", "sizeof"):
                return f"{py_op}{self._expr(node.operand)})"
            return f"{py_op}{self._expr(node.operand)}"
        if isinstance(node, CallExpr):
            args = ", ".join(self._expr(a) for a in node.args)
            kwargs = ", ".join(f"{k}={self._expr(v)}" for k, v in node.kwargs)
            all_args = ", ".join(filter(None, [args, kwargs]))
            return f"{self._expr(node.callee)}({all_args})"
        if isinstance(node, IndexExpr):
            return f"{self._expr(node.obj)}[{self._expr(node.index)}]"
        if isinstance(node, FieldExpr):
            return f"{self._expr(node.obj)}.{node.field}"
        if isinstance(node, LambdaExpr):
            params = self._render_lambda_params(node.params)
            if node.body:
                return f"lambda {params}: {self._expr(node.body)}"
            # Block lambda: fn(x) { ... }
            if node.block:
                stmts = node.block.stmts if isinstance(node.block, BlockStmt) else [node.block]
                # Single expression statement → inline lambda
                if len(stmts) == 1 and isinstance(stmts[0], ExprStmt):
                    return f"lambda {params}: {self._expr(stmts[0].expr)}"
                if len(stmts) == 1 and isinstance(stmts[0], ReturnStmt) and stmts[0].value:
                    return f"lambda {params}: {self._expr(stmts[0].value)}"
                # Multi-statement → hoist to a named function
                self._lambda_counter += 1
                fn_name = f"_ltl_lambda_{self._lambda_counter}"
                # Build the hoisted function source using a temporary writer
                saved = self._w
                self._w = _W()
                self._w += f"def {fn_name}({params}):"
                with self._w.indent():
                    for s in stmts:
                        s.accept(self)
                hoisted_code = self._w.getvalue()
                self._w = saved
                self._hoisted_lambdas.append(hoisted_code)
                return fn_name
            return f"lambda {params}: None  # block lambda"
        if isinstance(node, ListExpr):
            return f"[{', '.join(self._expr(e) for e in node.elements)}]"
        if isinstance(node, MapExpr):
            pairs = ", ".join(f"{self._expr(k)}: {self._expr(v)}"
                              for k, v in node.pairs)
            return "{" + pairs + "}"
        if isinstance(node, TupleExpr):
            return f"({', '.join(self._expr(e) for e in node.elements)},)"
        if isinstance(node, AwaitExpr):
            return f"await {self._expr(node.value)}"
        if isinstance(node, CastExpr):
            return f"{node.target.name}({self._expr(node.value)})"
        if isinstance(node, RangeExpr):
            end_expr = self._expr(node.end)
            adj = " + 1" if node.inclusive else ""
            return f"range({self._expr(node.start)}, {end_expr}{adj})"
        if isinstance(node, InterpolatedStr):
            parts = []
            for kind, val in node.parts:
                if kind == "str":
                    parts.append(val.replace("{", "{{").replace("}", "}}"))
                else:
                    # Swap " → ' inside expression slots to avoid f-string conflicts
                    safe_val = val.replace('"', "'")
                    parts.append("{" + safe_val + "}")
            return 'f"' + "".join(parts) + '"'
        # v1.1 expressions
        if isinstance(node, SelfExpr):
            return "self"
        if isinstance(node, StructLiteral):
            fields = ", ".join(f"{k}={self._expr(v)}" for k, v in node.fields)
            return f"{node.name}({fields})"
        if isinstance(node, YieldExpr):
            val = self._expr(node.value) if node.value else ""
            return f"(yield {val})"
        if isinstance(node, SpawnExpr):
            return f"_asyncio.ensure_future({self._expr(node.call)})"
        # v1.6 concurrency expressions
        if isinstance(node, ChannelExpr):
            cap = self._expr(node.capacity) if node.capacity else "0"
            return f"_Channel({cap})"
        if isinstance(node, CancelExpr):
            return "_CancellationToken()"
        if isinstance(node, ParallelExpr):
            items = self._expr(node.items)
            func = self._expr(node.func)
            if node.kind == "map":
                return f"_parallel_map({func}, {items})"
            elif node.kind == "filter":
                return f"_parallel_filter({func}, {items})"
            elif node.kind == "reduce":
                init = self._expr(node.init) if node.init else "None"
                return f"_parallel_reduce({func}, {items}, {init})"
            return f"_parallel_map({func}, {items})"
        if isinstance(node, BlockStmt):
            # Empty block used as an expression = empty map literal {}
            if not node.stmts:
                return "{}"
            # Inline block — render as immediately invoked lambda
            stmts = "\n    ".join(self._stmt_str(s) for s in node.stmts)
            return f"(lambda: ({stmts}))()"
        # v1.3 expressions
        if isinstance(node, ProbeExpr):
            inner = self._expr(node.value)
            return (f"(lambda _v: {{'type': type(_v).__name__, 'value': _v, "
                    f"'len': len(_v) if hasattr(_v, '__len__') else None}})({inner})")
        if isinstance(node, TryExpr):
            # try { ... } recover EType(e) { ... } as expression
            # Emitted as: (_ltl_try_helper function defined inline)
            # We use a nested lambda approach via exec — simpler: a named helper
            # emitted just before the enclosing statement (handled at stmt level)
            # For now, wrap in a self-calling closure using the statement visitor
            return self._try_expr_to_iife(node)
        if isinstance(node, PropagateExpr):
            return f"_ltl_propagate({self._expr(node.value)})"
        if isinstance(node, ChainExpr):
            return f"({self._expr(node.error)}).caused_by({self._expr(node.cause)})"
        if isinstance(node, ComprehensionExpr):
            cond = f" if {self._expr(node.condition)}" if node.condition else ""
            if node.kind == "set":
                return f"{{{self._expr(node.expr)} for {node.var} in {self._expr(node.iter)}{cond}}}"
            elif node.kind == "map":
                return f"{{{self._expr(node.expr)} for {node.var} in {self._expr(node.iter)}{cond}}}"
            return f"[{self._expr(node.expr)} for {node.var} in {self._expr(node.iter)}{cond}]"
        if isinstance(node, GuardExpr):
            return f"(None if not ({self._expr(node.condition)}) else True)"
        if isinstance(node, WhereClause):
            binds = "; ".join(self._stmt_str(s) for s in node.bindings.stmts)
            return f"(lambda: ({binds}, {self._expr(node.expr)})[-1])()"
        if isinstance(node, SpreadExpr):
            return f"*{self._expr(node.value)}"
        if isinstance(node, TernaryExpr):
            return f"({self._expr(node.then_val)} if {self._expr(node.condition)} else {self._expr(node.else_val)})"
        if isinstance(node, TernaryExpr):
            return f"({self._expr(node.then_val)} if {self._expr(node.condition)} else {self._expr(node.else_val)})"
        # v1.5 — ResultExpr: Result::Ok(v) → Ok(v), Result::Err(e) → Err(e)
        if isinstance(node, ResultExpr):
            val = self._expr(node.value) if node.value is not None else "None"
            return f"{node.variant}({val})"
        # v1.5 — OptionExpr: Option::Some(v) → Some(v), Option::None → None_
        if isinstance(node, OptionExpr):
            if node.variant == "None" or node.value is None:
                return "None_"
            return f"Some({self._expr(node.value)})"
        # v1.5 — TypeMatchExpr used as value expression → IIFE
        if isinstance(node, TypeMatchExpr):
            return self._type_match_expr_iife(node)
        # v1.5 — Pattern nodes referenced directly as expressions (rare, e.g. in _expr fallback)
        if isinstance(node, WildcardPattern):
            return "_"
        if isinstance(node, BindingPattern):
            return node.name
        if isinstance(node, LiteralPattern):
            return self._expr(node.value)
        if isinstance(node, EnumVariantPattern):
            if node.fields:
                fields = ", ".join(self._render_type_pattern(f) for f in node.fields)
                return f"{node.variant_name}({fields})"
            return node.variant_name
        # v1.8 — metaprogramming expression nodes
        if isinstance(node, MacroInvocation):
            args = ", ".join(self._expr(a) for a in node.args)
            return f"_macro_{node.name}({args})"
        if isinstance(node, ReflectExpr):
            return f'_type_info("{node.target}")'
        if isinstance(node, QuoteExpr):
            stmts = []
            if hasattr(node.body, 'stmts'):
                for s in node.body.stmts:
                    stmts.append(repr(type(s).__name__))
            return '{"__ast__": [' + ", ".join(stmts) + ']}'
        if isinstance(node, UnquoteExpr):
            return self._expr(node.expr)
        return "None"

    def _stmt_str(self, node) -> str:
        w = _W()
        old_w = self._w
        self._w = w
        node.accept(self)
        self._w = old_w
        return w.getvalue().strip()

    def _try_expr_to_iife(self, node: TryExpr) -> str:
        """Emit try { ... } recover ... as an immediately-invoked helper function.

        The last ExprStmt in each branch becomes the implicit return value,
        captured via ``_ltl_r``:

            def _ltl_try_N():
                _ltl_r = None
                try:
                    <body stmts>
                    _ltl_r = <last-expr if ExprStmt>
                except ExcType as binding:
                    <recovery stmts>
                    _ltl_r = <last-expr if ExprStmt>
                finally:
                    <ensure stmts>
                return _ltl_r
            result = _ltl_try_N()
        """
        _exc_map = {
            "Error":          "Exception",
            "RuntimeError":   "RuntimeError",
            "ValueError":     "ValueError",
            "TypeError":      "TypeError",
            "IndexError":     "IndexError",
            "KeyError":       "KeyError",
            "IOError":        "IOError",
            "DivisionError":  "ZeroDivisionError",
            "OverflowError":  "OverflowError",
            "NotFoundError":  "FileNotFoundError",
            "AssertionError": "AssertionError",
        }

        if not hasattr(self, '_try_counter'):
            self._try_counter = 0
        self._try_counter += 1
        fn_name = f"_ltl_try_{self._try_counter}"

        def emit_block_with_capture(block: "BlockStmt", w: _W):
            """Emit block stmts; last ExprStmt sets _ltl_r."""
            stmts = block.stmts if block else []
            for i, stmt in enumerate(stmts):
                is_last = (i == len(stmts) - 1)
                if is_last and isinstance(stmt, ExprStmt):
                    w += f"_ltl_r = {self._expr(stmt.expr)}"
                elif is_last and isinstance(stmt, ReturnStmt):
                    # Return becomes: set _ltl_r then return
                    if stmt.value:
                        w += f"_ltl_r = {self._expr(stmt.value)}"
                    w += "return _ltl_r"
                else:
                    old_w = self._w
                    self._w = w
                    stmt.accept(self)
                    self._w = old_w

        self._w += f"def {fn_name}():"
        with self._w.indent():
            self._w += "_ltl_r = None"
            self._w += "try:"
            with self._w.indent():
                emit_block_with_capture(node.body, self._w)
            for clause in node.recoveries:
                py_exc = _exc_map.get(clause.error_type,
                                      clause.error_type or "Exception") \
                         if clause.error_type else "Exception"
                exc_decl = f"{py_exc} as {clause.binding}" if clause.binding else py_exc
                self._w += f"except {exc_decl}:"
                with self._w.indent():
                    emit_block_with_capture(clause.body, self._w)
            if node.ensure:
                self._w += "finally:"
                with self._w.indent():
                    old_w = self._w
                    node.ensure.accept(self)
            self._w += "return _ltl_r"
        self._w += ""
        return f"{fn_name}()"

    def _type_match_expr_iife(self, node: TypeMatchExpr) -> str:
        """Emit a TypeMatchExpr used as a value — wraps match/case in a lambda IIFE.

        let x = match v { Result::Ok(n) => n, _ => 0 }
            →
        def _ltl_tmatch_N():
            match v:
                case _LtlOk(n):
                    return n
                case _:
                    return 0
        x = _ltl_tmatch_N()
        """
        if not hasattr(self, '_tmatch_counter'):
            self._tmatch_counter = 0
        self._tmatch_counter += 1
        fn_name = f"_ltl_tmatch_{self._tmatch_counter}"
        subject = self._expr(node.subject)

        self._w += f"def {fn_name}():"
        with self._w.indent():
            if self._use_match:
                self._w += f"match {subject}:"
                with self._w.indent():
                    for arm in node.arms:
                        pat = self._render_type_pattern(arm.pattern)
                        guard = f" if {self._expr(arm.guard)}" if arm.guard else ""
                        self._w += f"case {pat}{guard}:"
                        with self._w.indent():
                            if arm.body:
                                # last ExprStmt becomes return value
                                stmts = arm.body.stmts if arm.body else []
                                for i, stmt in enumerate(stmts):
                                    if i == len(stmts) - 1 and isinstance(stmt, ExprStmt):
                                        self._w += f"return {self._expr(stmt.expr)}"
                                    else:
                                        old_w = self._w; self._w = self._w
                                        stmt.accept(self)
                            elif arm.value:
                                self._w += f"return {self._expr(arm.value)}"
                            else:
                                self._w += "return None"
            else:
                self._w += f"_s = {subject}"
                first = True
                for arm in node.arms:
                    pat = self._render_type_pattern(arm.pattern)
                    guard = f" and ({self._expr(arm.guard)})" if arm.guard else ""
                    kw = "if" if first else "elif"
                    self._w += f"{kw} True{guard}:  # pattern: {pat}"
                    with self._w.indent():
                        if arm.value:
                            self._w += f"return {self._expr(arm.value)}"
                        else:
                            self._w += "return None"
                    first = False
            self._w += "return None"
        self._w += ""
        return f"{fn_name}()"

    def generic_visit(self, node: Node):
        pass  # silently skip unknown nodes in expression context

    # ── v1.6 concurrency visitors ─────────────────────────────────────────

    def visit_SelectStmt(self, node: SelectStmt):
        """
        select { msg from ch => { ... } ... }
        →  Python polling loop using try_recv / try_send
        """
        self._w += "# select"
        self._w += "import time as _time"
        self._w += "_sel_done = False"
        self._w += "while not _sel_done:"
        with self._w.indent():
            for arm in node.arms:
                if arm.kind == "recv":
                    ch = self._expr(arm.channel)
                    self._w += f"_sel_val = {ch}.try_recv()"
                    self._w += "if _sel_val is not None:"
                    with self._w.indent():
                        if arm.binding:
                            self._w += f"{arm.binding} = _sel_val"
                        arm.body.accept(self)
                        self._w += "_sel_done = True"
                        self._w += "break"
                elif arm.kind == "send":
                    ch = self._expr(arm.channel)
                    val = self._expr(arm.value)
                    self._w += f"if {ch}.try_send({val}):"
                    with self._w.indent():
                        arm.body.accept(self)
                        self._w += "_sel_done = True"
                        self._w += "break"
                elif arm.kind == "timeout":
                    ms = self._expr(arm.value)
                    # emit a one-shot timeout check using monotonic clock
                    self._w += "if not hasattr(_sel_done, '_sel_t0'):"
                    with self._w.indent():
                        self._w += "_sel_t0 = _time.monotonic()"
                    self._w += f"if (_time.monotonic() - _sel_t0) * 1000 >= {ms}:"
                    with self._w.indent():
                        arm.body.accept(self)
                        self._w += "_sel_done = True"
                        self._w += "break"
                elif arm.kind == "default":
                    arm.body.accept(self)
                    self._w += "_sel_done = True"
                    self._w += "break"
            self._w += "_time.sleep(0.001)"

    def visit_NurseryBlock(self, node: NurseryBlock):
        """nursery { ... } → with Nursery() as _nursery: ..."""
        self._w += "from lateralus_lang.async_runtime import Nursery as _Nursery"
        name = node.name or "_nursery"
        self._w += f"with _Nursery() as {name}:"
        with self._w.indent():
            if node.body:
                node.body.accept(self)
            else:
                self._w += "pass"

    def visit_AsyncForStmt(self, node: AsyncForStmt):
        """async for x in stream { ... } → async for x in stream: ..."""
        self._w += f"async for {node.var} in {self._expr(node.iter)}:"
        with self._w.indent():
            if node.body:
                node.body.accept(self)
            else:
                self._w += "pass"

    # ── v1.7 — Conditional Compilation ──────────────────────────────────

    def visit_CfgExpr(self, node: CfgExpr):
        """cfg!(key, "value") → True/False based on build context."""
        # If a CfgContext is set on the transpiler, evaluate at compile time;
        # otherwise default to True.
        if hasattr(self, '_cfg_context') and self._cfg_context:
            val = self._cfg_context.evaluate(node.key, node.value)
        else:
            val = True
        return "True" if val else "False"

    # ── v1.8 — Metaprogramming ─────────────────────────────────────────

    def visit_ConstFnDecl(self, node: ConstFnDecl):
        """const fn → regular def with a @_const_fn marker comment.

        In a full implementation the compiler would evaluate at compile time
        and inline results.  For the Python target we emit a normal function
        wrapped in a cache so repeated calls are O(1).
        """
        params_str = self._render_params(node.params)
        self._w += "# [const fn] — evaluated at compile time"
        self._w += "@_lru_cache(maxsize=None)"
        self._w += f"def {node.name}({params_str}):"
        with self._w.indent():
            if node.body:
                node.body.accept(self)
            else:
                self._w += "pass"
        self._w += ""

    def visit_MacroDecl(self, node: MacroDecl):
        """macro name!(...) { body } → stored in _macro_registry for expansion.

        At the Python level we emit the macro as a regular function whose
        parameters are the macro arguments.
        """
        params_str = ", ".join(node.params) if node.params else ""
        self._w += f"# [macro] {node.name}!"
        self._w += f"def _macro_{node.name}({params_str}):"
        with self._w.indent():
            if node.body:
                node.body.accept(self)
            else:
                self._w += "pass"
        self._w += ""

    def visit_MacroInvocation(self, node: MacroInvocation):
        """name!(args) → call the expanded macro function."""
        args_str = ", ".join(self._expr(a) for a in node.args)
        return f"_macro_{node.name}({args_str})"

    def visit_CompTimeBlock(self, node: CompTimeBlock):
        """comptime { stmts } → inline the block as regular code with a marker."""
        self._w += "# [comptime] — compile-time evaluated block"
        if node.body:
            node.body.accept(self)

    def visit_ReflectExpr(self, node: ReflectExpr):
        """reflect!(Type) → _type_info("Type") at runtime."""
        return f'_type_info("{node.target}")'

    def visit_QuoteExpr(self, node: QuoteExpr):
        """quote { expr } → string representation of the AST fragment."""
        # In a full implementation this would produce an AST object.
        # For Python target we emit a dict describing the block.
        if node.body and hasattr(node.body, 'stmts') and node.body.stmts:
            # Capture inner expressions as string literals
            parts = []
            for stmt in node.body.stmts:
                parts.append(self._expr(stmt) if hasattr(stmt, 'accept') else repr(stmt))
            return '{"__ast__": [' + ", ".join(parts) + ']}'
        return '{"__ast__": []}'

    def visit_UnquoteExpr(self, node: UnquoteExpr):
        """$ident / ${expr} → splice the value directly."""
        return self._expr(node.expr) if node.expr else '""'

    def _get_derive_traits(self, decorators) -> list[str]:
        """Extract trait names from @derive(Trait1, Trait2, ...) decorators."""
        traits: list[str] = []
        for d in (decorators or []):
            if d.name == "derive":
                for arg in d.args:
                    if isinstance(arg, Ident):
                        traits.append(arg.name)
                    elif isinstance(arg, Literal) and isinstance(arg.value, str):
                        traits.append(arg.value)
        return traits

    def _emit_derive_methods(self, node, traits: list[str]):
        """Auto-generate methods for @derive(...) traits on a struct/enum."""
        name = node.name
        fields = getattr(node, 'fields', []) or []
        field_names = [f.name for f in fields]

        for trait in traits:
            trait_lower = trait.lower()
            if trait_lower == "debug":
                self._w += ""
                self._w += "def __repr__(self):"
                with self._w.indent():
                    if field_names:
                        parts = ", ".join(f'{fn}={{self.{fn}!r}}' for fn in field_names)
                        self._w += f'return f"{name}({parts})"'
                    else:
                        self._w += f'return "{name}()"'

            elif trait_lower == "display":
                self._w += ""
                self._w += "def __str__(self):"
                with self._w.indent():
                    if field_names:
                        parts = ", ".join(f'{{self.{fn}}}' for fn in field_names)
                        self._w += f'return f"{name}({parts})"'
                    else:
                        self._w += f'return "{name}"'

            elif trait_lower == "eq":
                self._w += ""
                self._w += "def __eq__(self, other):"
                with self._w.indent():
                    self._w += f"if not isinstance(other, {name}):"
                    with self._w.indent():
                        self._w += "return NotImplemented"
                    if field_names:
                        conds = " and ".join(f"self.{fn} == other.{fn}" for fn in field_names)
                        self._w += f"return {conds}"
                    else:
                        self._w += "return True"

            elif trait_lower == "hash":
                self._w += ""
                self._w += "def __hash__(self):"
                with self._w.indent():
                    if field_names:
                        tup = ", ".join(f"self.{fn}" for fn in field_names)
                        self._w += f"return hash(({tup},))"
                    else:
                        self._w += f"return hash('{name}')"

            elif trait_lower == "clone":
                self._w += ""
                self._w += "def clone(self):"
                with self._w.indent():
                    if field_names:
                        args = ", ".join(f"{fn}=self.{fn}" for fn in field_names)
                        self._w += f"return {name}({args})"
                    else:
                        self._w += f"return {name}()"

            elif trait_lower == "default":
                self._w += ""
                self._w += "@classmethod"
                self._w += "def default(cls):"
                with self._w.indent():
                    if field_names:
                        defaults = []
                        for f in fields:
                            if f.default:
                                defaults.append(f"{f.name}={self._expr(f.default)}")
                            elif f.type_ and hasattr(f.type_, 'name'):
                                tname = f.type_.name.lower()
                                if tname in ("int", "float"):
                                    defaults.append(f"{f.name}=0")
                                elif tname == "str":
                                    defaults.append(f'{f.name}=""')
                                elif tname == "bool":
                                    defaults.append(f"{f.name}=False")
                                elif tname in ("list", "array"):
                                    defaults.append(f"{f.name}=[]")
                                else:
                                    defaults.append(f"{f.name}=None")
                            else:
                                defaults.append(f"{f.name}=None")
                        self._w += f"return cls({', '.join(defaults)})"
                    else:
                        self._w += "return cls()"

            elif trait_lower == "serialize":
                self._w += ""
                self._w += "def to_dict(self):"
                with self._w.indent():
                    if field_names:
                        self._w += "return {"
                        with self._w.indent():
                            for fn in field_names:
                                self._w += f'"{fn}": self.{fn},'
                        self._w += "}"
                    else:
                        self._w += "return {}"

            elif trait_lower == "deserialize":
                self._w += ""
                self._w += "@classmethod"
                self._w += "def from_dict(cls, data):"
                with self._w.indent():
                    if field_names:
                        args = ", ".join(f'{fn}=data.get("{fn}")' for fn in field_names)
                        self._w += f"return cls({args})"
                    else:
                        self._w += "return cls()"


# ─────────────────────────────────────────────────────────────────────────────
# Convenience
# ─────────────────────────────────────────────────────────────────────────────

def transpile_to_python(program: Program, use_match_stmt: bool = True) -> str:
    """Transpile a parsed LTL Program AST to Python 3 source."""
    return PythonTranspiler(use_match_stmt=use_match_stmt).transpile(program)
