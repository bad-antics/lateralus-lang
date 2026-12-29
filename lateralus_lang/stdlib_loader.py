# ===================================================================
# lateralus_lang/stdlib_loader.py
# -------------------------------------------------------------------
# Loads `import <name>` statements from the .ltl stdlib directory and
# inlines the module's functions into the importing program, prefixed
# with the module name.
#
# Why this exists
# ---------------
# `stdlib/*.ltl` holds 145 modules (xxhash, lz4, chacha20, aho_corasick,
# radix_sort, rope, roaring, …) but nothing ever loaded them.  The Python
# code generator only knew how to translate a handful of module paths
# (`io`, `math`, `time`, `random`, `science`, `algorithms`, `data`,
# `crypto`); anything else fell through to `import <path> as <path>`,
# which the CPython runtime then rejected with ModuleNotFoundError.
#
# The examples and tests that use those modules
# (`examples/spiral_speedway.ltl`, `tests/stdlib_spiral_wave_7.ltl`) were
# therefore dead on arrival — they call `xxhash_hash64_str(...)`,
# `rope_insert(...)`, `radix_sort_radix_sort_u32(...)` and friends, i.e.
# the module-qualified spelling.
#
# With this loader, `import xxhash` makes `xxhash_hash64` available and
# the module-qualified calls in those files resolve.
#
# Naming
# ------
# A module's `pub fn hash64` becomes `<module>_hash64`.  Private helpers
# keep their bare names inside the module but are prefixed too, so that
# two modules can define the same helper without colliding.  Every name a
# module introduces is prefixed, which keeps the module's namespace
# self-contained.
#
# Recursion
# ---------
# Modules may import other modules; imports are resolved depth-first with
# a cycle guard.
# ===================================================================

from __future__ import annotations

import pathlib
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from .ast_nodes import (
    FnDecl,
    ImportStmt,
    LetDecl,
    Program,
    Stmt,
)
from .lexer import LexError
from .parser import ParseError

# The directory holding the .ltl stdlib: <repo>/stdlib
STDLIB_DIR = pathlib.Path(__file__).resolve().parent.parent / "stdlib"

# Module names that are backed by a Python module rather than a .ltl file.
# The code generator handles these itself; the loader must not try to
# inline a .ltl for them.
_PYTHON_BACKED = {
    "io", "math", "time", "random", "polyglot",
    "science", "algorithms", "data", "crypto",
    "strings", "collections",
}

# Module paths the generator already maps (see codegen/python.py
# `_alias_map`).  "stdlib.<name>" is accepted as an alias for "<name>".
_GENERATOR_HANDLED = {
    "io", "math", "time", "random", "polyglot",
    "science", "algorithms", "data", "crypto",
    "strings", "collections",
}


@dataclass
class LoadedModule:
    """One stdlib module that was inlined into the program."""
    name: str
    path: pathlib.Path
    exported: List[str] = field(default_factory=list)   # prefixed names
    deps: List[str] = field(default_factory=list)       # modules it imports


@dataclass
class SkippedModule:
    """A module that was requested but could not be inlined."""
    name: str
    reason: str


@dataclass
class LoadResult:
    """Outcome of a stdlib load pass."""
    loaded: List[LoadedModule] = field(default_factory=list)
    skipped: List[SkippedModule] = field(default_factory=list)


class StdlibLoadError(Exception):
    """Raised when a requested module cannot be found or loaded."""


def stdlib_dir() -> pathlib.Path:
    return STDLIB_DIR


def _module_path(name: str) -> Optional[pathlib.Path]:
    """Return the .ltl path for a module name, or None if there isn't one."""
    if not name or "/" in name or "\\" in name:
        return None
    if not name.replace("_", "").isalnum():
        return None
    path = STDLIB_DIR / f"{name}.ltl"
    return path if path.is_file() else None


def _prefixed(name: str, module: str) -> str:
    return f"{module}_{name}"


def _rewrite_module_body(
    body: List[Stmt],
    module: str,
    renamed: Dict[str, str],
) -> List[Stmt]:
    """Rename every top-level name a module declares.

    `renamed` maps the module-local name to the prefixed name; it is
    updated in place so callers can see what was exported.
    """
    out: List[Stmt] = []
    for stmt in body:
        if isinstance(stmt, FnDecl):
            new_name = _prefixed(stmt.name, module)
            renamed[stmt.name] = new_name
            stmt.name = new_name
            out.append(stmt)
        elif isinstance(stmt, LetDecl):
            # Module-level constants are also namespaced.
            new_name = _prefixed(stmt.name, module)
            renamed[stmt.name] = new_name
            stmt.name = new_name
            out.append(stmt)
        else:
            out.append(stmt)
    return out


def _rewrite_calls(body: List[Stmt], renamed: Dict[str, str]) -> None:
    """Rewrite references to renamed module-local names.

    Walks the whole statement tree and replaces every identifier that was
    renamed.  Only names the module itself declared are touched, so
    builtins and names from other modules are left alone.

    The walk is generic — it recurses over every dataclass field rather
    than enumerating statement types — so nested constructs (`if`/`elif`
    arms, `match` arms, `while` bodies, closures) are all covered without
    having to be listed here.

    Expressions and statements are handled by separate visitors, because
    an identifier only lives in an expression: a call's callee is an
    `Ident` node, and a function's name is a plain string on the
    statement.
    """
    import dataclasses

    def rename_ident(node) -> None:
        """Rename an identifier node in place, if it was renamed."""
        if node is None:
            return
        name = getattr(node, "name", None)
        if isinstance(name, str) and name in renamed:
            try:
                node.name = renamed[name]
            except Exception:
                pass

    def visit_expr(node) -> None:
        """Walk an expression tree, renaming identifiers."""
        if node is None or not dataclasses.is_dataclass(node):
            return
        rename_ident(node)
        for f in dataclasses.fields(node):
            child = getattr(node, f.name, None)
            if child is None:
                continue
            if isinstance(child, list):
                for c in child:
                    if dataclasses.is_dataclass(c):
                        visit_expr(c)
                    elif isinstance(c, tuple):
                        for cc in c:
                            if dataclasses.is_dataclass(cc):
                                visit_expr(cc)
            elif dataclasses.is_dataclass(child):
                visit_expr(child)

    def visit_stmt(stmt) -> None:
        """Walk a statement tree."""
        if stmt is None:
            return
        if isinstance(stmt, FnDecl):
            if stmt.name in renamed:
                stmt.name = renamed[stmt.name]
            if stmt.body:
                visit_stmt(stmt.body)
            return
        if not dataclasses.is_dataclass(stmt):
            return
        for f in dataclasses.fields(stmt):
            child = getattr(stmt, f.name, None)
            if child is None:
                continue
            if isinstance(child, list):
                for c in child:
                    if dataclasses.is_dataclass(c):
                        # A statement slot may hold a statement or an
                        # expression; try the statement visitor first and
                        # fall back to the expression visitor.
                        if isinstance(c, Stmt):
                            visit_stmt(c)
                        else:
                            visit_expr(c)
                    elif isinstance(c, tuple):
                        for cc in c:
                            if dataclasses.is_dataclass(cc):
                                if isinstance(cc, Stmt):
                                    visit_stmt(cc)
                                else:
                                    visit_expr(cc)
            elif dataclasses.is_dataclass(child):
                if isinstance(child, Stmt):
                    visit_stmt(child)
                else:
                    visit_expr(child)

    for s in body:
        visit_stmt(s)


def _unsupported_features(body: List[Stmt]) -> List[str]:
    """Names of language features a module uses that the backend cannot emit.

    Some stdlib modules are written against language features that have no
    backend implementation yet — raw pointer access (`deref`, `addr_of`,
    `volatile`).  Emitting those modules produces Python that fails with
    a confusing syntax error, so they are detected up front and reported
    against the module instead.
    """
    import dataclasses

    from .ast_nodes import AddrOfExpr, DerefExpr, VolatileExpr

    found: List[str] = []

    def visit(node) -> None:
        if node is None or not dataclasses.is_dataclass(node):
            return
        if isinstance(node, DerefExpr):
            found.append("deref")
        elif isinstance(node, AddrOfExpr):
            found.append("addr_of")
        elif isinstance(node, VolatileExpr):
            found.append("volatile")
        for f in dataclasses.fields(node):
            child = getattr(node, f.name, None)
            if child is None:
                continue
            if isinstance(child, list):
                for c in child:
                    if dataclasses.is_dataclass(c):
                        visit(c)
                    elif isinstance(c, tuple):
                        for cc in c:
                            if dataclasses.is_dataclass(cc):
                                visit(cc)
            elif dataclasses.is_dataclass(child):
                visit(child)

    for s in body:
        visit(s)
    # Stable, de-duplicated order.
    return sorted(set(found))


def load_stdlib_modules(
    program: Program,
    *,
    stdlib: Optional[pathlib.Path] = None,
) -> "LoadResult":
    """Inline every stdlib module `program` imports.

    Returns a LoadResult with the modules that were inlined and the ones
    that could not be (with the reason).  A module that cannot be loaded
    never fails the whole program: its import is dropped and the caller
    gets a warning, so the program still compiles and the user sees a
    NameError naming the function they actually called.
    """
    root = stdlib or STDLIB_DIR
    if not root.is_dir():
        return LoadResult(loaded=[], skipped=[])

    loaded: List[LoadedModule] = []
    skipped: List[SkippedModule] = []
    seen: Set[str] = set()
    in_progress: Set[str] = set()
    # module name -> {its own names: prefixed names}
    module_renames: Dict[str, Dict[str, str]] = {}
    # module name -> parsed body, in load order
    bodies: Dict[str, List[Stmt]] = {}

    def resolve(name: str) -> Optional[str]:
        """Normalise a module path to a stdlib module name."""
        n = name.strip()
        if n.startswith("stdlib."):
            n = n[len("stdlib."):]
        if not n or "." in n:
            return None
        if n in _GENERATOR_HANDLED:
            return None
        return n

    def load(name: str) -> None:
        if name in seen or name in in_progress:
            return
        in_progress.add(name)
        path = root / f"{name}.ltl"
        if not path.is_file():
            in_progress.discard(name)
            skipped.append(SkippedModule(name, f"no module file at {path}"))
            seen.add(name)
            return

        # Parse the module with the project's own parser.
        from .parser import parse

        try:
            mod_src = path.read_text(encoding="utf-8")
        except OSError as exc:
            in_progress.discard(name)
            skipped.append(SkippedModule(name, f"cannot read {path}: {exc}"))
            seen.add(name)
            return

        try:
            mod_ast = parse(mod_src, str(path))
        except (LexError, ParseError) as exc:
            # The module is written in syntax this compiler does not
            # support yet.  Skip it rather than failing the whole program:
            # the import is dropped below, so the user gets a NameError
            # naming the function they actually called, instead of a
            # misleading ModuleNotFoundError.
            in_progress.discard(name)
            skipped.append(SkippedModule(
                name,
                f"{exc}\n  (the module uses syntax this compiler does "
                f"not support yet)"))
            seen.add(name)
            return

        # Depth-first: a module's own imports are loaded (and spliced in)
        # before the module itself, so a dependency is always defined
        # before its user.
        deps: List[str] = []
        for imp in mod_ast.imports:
            dep = resolve(imp.path)
            if dep and dep not in deps:
                deps.append(dep)
                load(dep)

        # A module's import statements are dropped from the generated
        # Python: the dependency's functions are already inlined under
        # their own `<module>_` prefix, so an `import` line would only
        # make CPython look for a module that does not exist.
        mod_ast.imports = []

        # Modules written against raw-pointer features the backend cannot
        # emit are rejected with a clear message rather than producing
        # broken Python.
        unsupported = _unsupported_features(mod_ast.body)
        if unsupported:
            in_progress.discard(name)
            skipped.append(SkippedModule(
                name,
                f"uses language features that are not implemented in the "
                f"Python backend yet: {', '.join(unsupported)}"))
            seen.add(name)
            return

        # Rename the module's own declarations, then fix up references to
        # them.  Names the module imported from another module are already
        # prefixed (`base64_encode_url`), so they need no rewriting.
        local_renamed: Dict[str, str] = {}
        mod_body = _rewrite_module_body(list(mod_ast.body), name, local_renamed)
        _rewrite_calls(mod_body, local_renamed)

        module_renames[name] = local_renamed
        bodies[name] = mod_body
        seen.add(name)
        in_progress.discard(name)
        loaded.append(LoadedModule(name=name, path=path,
                                   exported=list(local_renamed.values()),
                                   deps=deps))

    # Collect the top-level imports of the program.
    wanted: List[str] = []
    for imp in program.imports:
        mod = resolve(imp.path)
        if mod and mod not in wanted:
            wanted.append(mod)

    for mod in wanted:
        load(mod)

    if not loaded and not skipped:
        return LoadResult(loaded=[], skipped=[])

    # A module may use names that another module defines without
    # importing it (e.g. `oauth2` calls `base64_encode_url`).  Those
    # names carry the *other* module's prefix already, so a module whose
    # names are referenced across module boundaries has to be loaded too.
    # Detect that by scanning the module bodies for identifiers that
    # match another module's exported names.
    module_stmts: List[Stmt] = []

    # Build an index of every exported name -> owning module.
    export_owner: Dict[str, str] = {}
    for m in loaded:
        for exported in m.exported:
            export_owner.setdefault(exported, m.name)

    def referenced_modules(stmts: List[Stmt]) -> Set[str]:
        """Which modules' exports does this body mention?"""
        import dataclasses
        found: Set[str] = set()

        def visit(node) -> None:
            if node is None or not dataclasses.is_dataclass(node):
                return
            name = getattr(node, "name", None)
            if isinstance(name, str) and name in export_owner:
                found.add(export_owner[name])
            for f in dataclasses.fields(node):
                child = getattr(node, f.name, None)
                if child is None:
                    continue
                if isinstance(child, list):
                    for c in child:
                        if dataclasses.is_dataclass(c):
                            visit(c)
                        elif isinstance(c, tuple):
                            for cc in c:
                                if dataclasses.is_dataclass(cc):
                                    visit(cc)
                elif dataclasses.is_dataclass(child):
                    visit(child)

        for s in stmts:
            visit(s)
        return found

    # Pull in modules that are referenced across module boundaries, and
    # repeat until the set stops growing.
    pending = list(wanted)
    while pending:
        mod = pending.pop()
        if mod in seen:
            continue
        load(mod)
        pending.extend(d for d in loaded[-1].deps if d not in seen)

    # Re-check for cross-module references now that every reachable
    # module is loaded.
    changed = True
    while changed:
        changed = False
        for m in list(loaded):
            for other in referenced_modules(bodies.get(m.name, [])):
                if other not in seen:
                    load(other)
                    pending.extend(d for d in loaded[-1].deps if d not in seen)
                    changed = True

    # Splice the module bodies in front of the program's own body, in
    # dependency order, and drop the import statements (the names are now
    # in scope directly).
    for m in loaded:
        module_stmts.extend(bodies.get(m.name, []))

    program.body = module_stmts + list(program.body)
    program.imports = []
    return LoadResult(loaded=loaded, skipped=skipped)
