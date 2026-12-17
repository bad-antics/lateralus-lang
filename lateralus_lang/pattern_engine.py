"""
lateralus_lang/pattern_engine.py
LATERALUS Pattern Matching Engine

Provides structural pattern matching beyond Python's `match` statement.
Supports:
  - Literal patterns:    42, "hello", True, None
  - Wildcard:            _
  - Binding:             name  (captures into variable)
  - Struct patterns:     Point { x: 0, y: _ }
  - List patterns:       [head, *tail]
  - Tuple patterns:      (a, b, c)
  - Range patterns:      1..10 (inclusive), 1..<10 (exclusive)
  - Guard patterns:      x if x > 0
  - OR patterns:         Red | Blue | Green
  - AND patterns:        x & int_guard
  - Type patterns:       int, float, str, bool, list
  - Regex patterns:      /^[A-Z]/
  - Deep path binding:   as-patterns: pattern @ name

The engine is used by the LATERALUS `match` expression compiler to implement
exhaustiveness checking and efficient decision trees.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Optional

# ---------------------------------------------------------------------------
# Match result
# ---------------------------------------------------------------------------

@dataclass
class MatchResult:
    """Result of matching a value against a pattern."""
    matched: bool
    bindings: dict[str, Any] = field(default_factory=dict)

    def __bool__(self) -> bool:
        return self.matched

    def merge(self, other: "MatchResult") -> "MatchResult":
        if not self.matched or not other.matched:
            return MatchResult(False)
        merged = {**self.bindings, **other.bindings}
        return MatchResult(True, merged)


MATCH_SUCCESS = MatchResult(True)
MATCH_FAILURE = MatchResult(False)


# ---------------------------------------------------------------------------
# Pattern kinds
# ---------------------------------------------------------------------------

class PatternKind(Enum):
    LITERAL    = auto()  # exact value
    WILDCARD   = auto()  # _  (matches anything, binds nothing)
    BINDING    = auto()  # name (matches anything, binds value)
    STRUCT     = auto()  # StructName { field: pattern, ... }
    LIST       = auto()  # [head, *tail] or [a, b, c]
    TUPLE      = auto()  # (a, b, c)
    RANGE      = auto()  # start..end or start..<end
    GUARD      = auto()  # pattern if predicate
    OR         = auto()  # pattern | pattern
    AND        = auto()  # pattern & pattern
    TYPE       = auto()  # int / float / str / list / dict
    REGEX      = auto()  # /regex/
    AS         = auto()  # pattern @ name
    NONE_CHECK = auto()  # None
    REST       = auto()  # *name (rest binding in list)


# ---------------------------------------------------------------------------
# Pattern nodes
# ---------------------------------------------------------------------------

@dataclass
class Pattern:
    kind: PatternKind
    value: Any = None
    children: list["Pattern"] = field(default_factory=list)
    name: str = ""
    extra: Any = None  # e.g., exclusive flag for range, type ref, etc.

    @classmethod
    def literal(cls, val: Any) -> "Pattern":
        return cls(kind=PatternKind.LITERAL, value=val)

    @classmethod
    def wildcard(cls) -> "Pattern":
        return cls(kind=PatternKind.WILDCARD)

    @classmethod
    def binding(cls, name: str) -> "Pattern":
        return cls(kind=PatternKind.BINDING, name=name)

    @classmethod
    def struct(cls, name: str, fields: dict[str, "Pattern"]) -> "Pattern":
        # children can store field patterns or extra can hold dict
        children = [cls(kind=PatternKind.BINDING, name=fname, extra=fpat) for fname, fpat in fields.items()]
        return cls(kind=PatternKind.STRUCT, name=name, children=children)

    @classmethod
    def list_pat(cls, elements: list["Pattern"]) -> "Pattern":
        return cls(kind=PatternKind.LIST, children=elements)

    @classmethod
    def tuple_pat(cls, elements: list["Pattern"]) -> "Pattern":
        return cls(kind=PatternKind.TUPLE, children=elements)

    @classmethod
    def range_pat(cls, start: Any, end: Any, exclusive: bool = False) -> "Pattern":
        return cls(kind=PatternKind.RANGE, value=(start, end), extra=exclusive)

    @classmethod
    def guard(cls, pat: "Pattern", predicate: Callable[[Any], bool]) -> "Pattern":
        return cls(kind=PatternKind.GUARD, children=[pat], extra=predicate)

    @classmethod
    def or_pat(cls, pats: list["Pattern"]) -> "Pattern":
        return cls(kind=PatternKind.OR, children=pats)

    @classmethod
    def and_pat(cls, pats: list["Pattern"]) -> "Pattern":
        return cls(kind=PatternKind.AND, children=pats)

    @classmethod
    def type_pat(cls, type_obj: Any) -> "Pattern":
        return cls(kind=PatternKind.TYPE, value=type_obj)

    @classmethod
    def regex_pat(cls, pattern_str: str) -> "Pattern":
        return cls(kind=PatternKind.REGEX, value=re.compile(pattern_str))

    @classmethod
    def as_pat(cls, pat: "Pattern", name: str) -> "Pattern":
        return cls(kind=PatternKind.AS, children=[pat], name=name)


# ---------------------------------------------------------------------------
# Match Engine Implementation
# ---------------------------------------------------------------------------

def match_pattern(value: Any, pattern: Pattern) -> MatchResult:
    """Match a value against a Pattern, returning a MatchResult with bindings."""
    
    if pattern.kind == PatternKind.WILDCARD:
        return MATCH_SUCCESS

    elif pattern.kind == PatternKind.BINDING:
        return MatchResult(True, {pattern.name: value})

    elif pattern.kind == PatternKind.LITERAL:
        # Strict equality, but allow int vs bool distinction
        if type(value) is not type(pattern.value):
            return MATCH_FAILURE
        if value == pattern.value:
            return MATCH_SUCCESS
        return MATCH_FAILURE

    elif pattern.kind == PatternKind.NONE_CHECK:
        if value is None:
            return MATCH_SUCCESS
        return MATCH_FAILURE

    elif pattern.kind == PatternKind.TYPE:
        t = pattern.value
        if isinstance(value, t):
            return MATCH_SUCCESS
        return MATCH_FAILURE

    elif pattern.kind == PatternKind.RANGE:
        # Range pattern: start..end or start..<end
        # Ensure value is numeric (int or float, excluding bool) before comparison
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return MATCH_FAILURE

        start, end = pattern.value
        exclusive = bool(pattern.extra)
        
        if exclusive:
            if start <= value < end:
                return MATCH_SUCCESS
        else:
            if start <= value <= end:
                return MATCH_SUCCESS
        return MATCH_FAILURE

    elif pattern.kind == PatternKind.REGEX:
        if not isinstance(value, str):
            return MATCH_FAILURE
        if pattern.value.search(value):
            return MATCH_SUCCESS
        return MATCH_FAILURE

    elif pattern.kind == PatternKind.OR:
        for subpat in pattern.children:
            res = match_pattern(value, subpat)
            if res.matched:
                return res
        return MATCH_FAILURE

    elif pattern.kind == PatternKind.AND:
        current_bindings: dict[str, Any] = {}
        for subpat in pattern.children:
            res = match_pattern(value, subpat)
            if not res.matched:
                return MATCH_FAILURE
            current_bindings.update(res.bindings)
        return MatchResult(True, current_bindings)

    elif pattern.kind == PatternKind.GUARD:
        base_pat = pattern.children[0]
        res = match_pattern(value, base_pat)
        if not res.matched:
            return MATCH_FAILURE
        predicate = pattern.extra
        try:
            # Predicate can be a function or expression
            if callable(predicate):
                if predicate(value):
                    return res
            elif bool(predicate):
                return res
        except Exception:
            pass
        return MATCH_FAILURE

    elif pattern.kind == PatternKind.AS:
        base_pat = pattern.children[0]
        res = match_pattern(value, base_pat)
        if not res.matched:
            return MATCH_FAILURE
        bindings = {**res.bindings, pattern.name: value}
        return MatchResult(True, bindings)

    elif pattern.kind == PatternKind.LIST:
        if not isinstance(value, (list, tuple)):
            return MATCH_FAILURE
        
        # Check for rest pattern (*tail)
        rest_idx = -1
        for i, p in enumerate(pattern.children):
            if p.kind == PatternKind.REST:
                rest_idx = i
                break

        if rest_idx == -1:
            if len(value) != len(pattern.children):
                return MATCH_FAILURE
            merged = MatchResult(True)
            for v_elem, p_elem in zip(value, pattern.children):
                res = match_pattern(v_elem, p_elem)
                if not res.matched:
                    return MATCH_FAILURE
                merged = merged.merge(res)
            return merged
        else:
            # List with rest pattern
            fixed_left = rest_idx
            fixed_right = len(pattern.children) - rest_idx - 1
            if len(value) < fixed_left + fixed_right:
                return MATCH_FAILURE

            merged = MatchResult(True)
            # Match left fixed elements
            for i in range(fixed_left):
                res = match_pattern(value[i], pattern.children[i])
                if not res.matched:
                    return MATCH_FAILURE
                merged = merged.merge(res)

            # Match rest elements
            rest_values = list(value[fixed_left : len(value) - fixed_right])
            rest_pat = pattern.children[rest_idx]
            if rest_pat.name:
                merged.bindings[rest_pat.name] = rest_values

            # Match right fixed elements
            for i in range(fixed_right):
                v_elem = value[len(value) - fixed_right + i]
                p_elem = pattern.children[rest_idx + 1 + i]
                res = match_pattern(v_elem, p_elem)
                if not res.matched:
                    return MATCH_FAILURE
                merged = merged.merge(res)

            return merged

    elif pattern.kind == PatternKind.TUPLE:
        if not isinstance(value, tuple) and not isinstance(value, list):
            return MATCH_FAILURE
        if len(value) != len(pattern.children):
            return MATCH_FAILURE
        merged = MatchResult(True)
        for v_elem, p_elem in zip(value, pattern.children):
            res = match_pattern(v_elem, p_elem)
            if not res.matched:
                return MATCH_FAILURE
            merged = merged.merge(res)
        return merged

    elif pattern.kind == PatternKind.STRUCT:
        # Struct pattern: StructName { field: pattern, ... }
        # value should be an object or dict representing a struct/dataclass
        if isinstance(value, dict):
            merged = MatchResult(True)
            for child in pattern.children:
                fname = child.name
                fpat = child.extra
                if fname not in value:
                    return MATCH_FAILURE
                res = match_pattern(value[fname], fpat)
                if not res.matched:
                    return MATCH_FAILURE
                merged = merged.merge(res)
            return merged
        else:
            # Check via attributes or dataclass fields
            merged = MatchResult(True)
            for child in pattern.children:
                fname = child.name
                fpat = child.extra
                if not hasattr(value, fname):
                    return MATCH_FAILURE
                fval = getattr(value, fname)
                res = match_pattern(fval, fpat)
                if not res.matched:
                    return MATCH_FAILURE
                merged = merged.merge(res)
            return merged

    return MATCH_FAILURE


# ---------------------------------------------------------------------------
# Match Expression and Exhaustiveness Checker
# ---------------------------------------------------------------------------

@dataclass
class MatchArm:
    pattern: Pattern
    guard: Optional[Callable[[Any], bool]] = None
    body: Any = None


class MatchExpr:
    """Compiled match expression with multiple arms."""
    def __init__(self, arms: list[MatchArm]):
        self.arms = arms

    def execute(self, value: Any) -> tuple[Any, dict[str, Any]]:
        """Execute match against value, returning (body, bindings) for first matching arm."""
        for arm in self.arms:
            pat = arm.pattern
            if arm.guard is not None:
                pat = Pattern.guard(pat, arm.guard)
            res = match_pattern(value, pat)
            if res.matched:
                return arm.body, res.bindings
        raise ValueError(f"Non-exhaustive match: value {value!r} matched no arms")


class ExhaustivenessChecker:
    """Checks whether a set of patterns covers all possible values of a type."""
    @staticmethod
    def check(patterns: list[Pattern], type_hint: Any = None) -> bool:
        # Basic implementation: check if any wildcard or catch-all binding exists
        for p in patterns:
            if p.kind in (PatternKind.WILDCARD, PatternKind.BINDING):
                return True
        return False


# ---------------------------------------------------------------------------
# Builtins & Parser placeholders
# ---------------------------------------------------------------------------

def get_pattern_builtins() -> dict[str, Any]:
    return {
        "match_pattern": match_pattern,
        "MatchResult": MatchResult,
        "Pattern": Pattern,
    }


def parse_pattern(source: str) -> Pattern:
    """Simple parser stub or helper for pattern DSL strings."""
    source = source.strip()
    if source == "_":
        return Pattern.wildcard()
    if re.match(r"^[a-z_][a-zA-Z0-9_]*$", source):
        return Pattern.binding(source)
    if source.isdigit():
        return Pattern.literal(int(source))
    if source.startswith('"') and source.endswith('"'):
        return Pattern.literal(source[1:-1])
    return Pattern.wildcard()