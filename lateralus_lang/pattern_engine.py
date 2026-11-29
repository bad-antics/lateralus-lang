"""Pattern engine for Lateralus: structural pattern matching primitives.

Provides ``Pattern`` constructors, ``match_pattern`` and ``MatchExpr``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------

@dataclass
class MatchResult:
    matched: bool
    bindings: Dict[str, Any] = field(default_factory=dict)


_NO_MATCH = None  # sentinel helper (results are built fresh to avoid sharing)


def _fail() -> MatchResult:
    return MatchResult(matched=False, bindings={})


# ---------------------------------------------------------------------------
# Pattern definitions
# ---------------------------------------------------------------------------

@dataclass
class Pattern:
    kind: str
    value: Any = None
    name: Optional[str] = None
    fields: Optional[Dict[str, "Pattern"]] = None
    items: Optional[List["Pattern"]] = None
    guard: Optional[Callable[[Any], bool]] = None

    # -- constructors -------------------------------------------------------
    @staticmethod
    def wildcard() -> "Pattern":
        return Pattern(kind="wildcard")

    @staticmethod
    def literal(value: Any) -> "Pattern":
        return Pattern(kind="literal", value=value)

    @staticmethod
    def binding(name: str) -> "Pattern":
        return Pattern(kind="binding", name=name)

    @staticmethod
    def struct(name: Optional[str], fields: Dict[str, "Pattern"]) -> "Pattern":
        return Pattern(kind="struct", name=name, fields=dict(fields))

    @staticmethod
    def sequence(items: List["Pattern"]) -> "Pattern":
        return Pattern(kind="sequence", items=list(items))


# ---------------------------------------------------------------------------
# Matching helpers
# ---------------------------------------------------------------------------

def _is_dataclass_instance(value: Any) -> bool:
    return hasattr(type(value), "__dataclass_fields__") or hasattr(
        value, "__dataclass_fields__"
    )


def _is_namedtuple(value: Any) -> bool:
    return isinstance(value, tuple) and hasattr(value, "_fields")


def _type_name_matches(value: Any, expected: str) -> bool:
    """Return True if ``value``'s class (or any base class) is named ``expected``.

    The check is applied uniformly to plain objects, dataclasses and
    namedtuples; being a dataclass must never bypass the name comparison.
    """
    for klass in type(value).__mro__:
        if klass is object and expected != "object":
            continue
        if klass.__name__ == expected:
            return True
    return False


def _get_field(value: Any, fname: str) -> Tuple[bool, Any]:
    if isinstance(value, dict):
        if fname in value:
            return True, value[fname]
        return False, None
    if _is_namedtuple(value):
        if fname in value._fields:
            return True, getattr(value, fname)
        return False, None
    if hasattr(value, fname):
        return True, getattr(value, fname)
    return False, None


def _match_struct(pat: Pattern, value: Any) -> MatchResult:
    # Enforce explicit type-name discrimination for every kind of value,
    # including dataclasses and namedtuples.  Previously dataclasses were
    # exempted from this check, letting unrelated types with identical
    # fields match.
    if pat.name is not None and not _type_name_matches(value, pat.name):
        return _fail()

    # An anonymous struct pattern only makes sense on structured values.
    if pat.name is None and not (
        isinstance(value, dict)
        or _is_dataclass_instance(value)
        or _is_namedtuple(value)
        or hasattr(value, "__dict__")
    ):
        return _fail()

    bindings: Dict[str, Any] = {}
    for fname, subpat in (pat.fields or {}).items():
        present, fvalue = _get_field(value, fname)
        if not present:
            return _fail()
        sub = match_pattern(fvalue, subpat)
        if not sub.matched:
            return _fail()
        bindings.update(sub.bindings)
    return MatchResult(matched=True, bindings=bindings)


def _match_sequence(pat: Pattern, value: Any) -> MatchResult:
    if not isinstance(value, (list, tuple)):
        return _fail()
    items = pat.items or []
    if len(items) != len(value):
        return _fail()
    bindings: Dict[str, Any] = {}
    for subpat, element in zip(items, value):
        sub = match_pattern(element, subpat)
        if not sub.matched:
            return _fail()
        bindings.update(sub.bindings)
    return MatchResult(matched=True, bindings=bindings)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def match_pattern(value: Any, pattern: Pattern) -> MatchResult:
    """Match ``value`` against ``pattern`` and return a ``MatchResult``."""
    kind = pattern.kind

    if kind == "wildcard":
        result = MatchResult(matched=True, bindings={})
    elif kind == "literal":
        result = (
            MatchResult(matched=True, bindings={})
            if value == pattern.value
            else _fail()
        )
    elif kind == "binding":
        result = MatchResult(matched=True, bindings={pattern.name: value})
    elif kind == "struct":
        result = _match_struct(pattern, value)
    elif kind == "sequence":
        result = _match_sequence(pattern, value)
    else:
        result = _fail()

    if result.matched and pattern.guard is not None:
        if not pattern.guard(value):
            return _fail()
    return result


class MatchExpr:
    """Fluent match expression: first matching arm wins."""

    def __init__(self, value: Any):
        self._value = value
        self._arms: List[Tuple[Pattern, Callable[[Dict[str, Any]], Any]]] = []

    def arm(
        self, pattern: Pattern, handler: Callable[[Dict[str, Any]], Any]
    ) -> "MatchExpr":
        self._arms.append((pattern, handler))
        return self

    def execute(self) -> Any:
        for pattern, handler in self._arms:
            result = match_pattern(self._value, pattern)
            if result.matched:
                return handler(result.bindings)
        raise ValueError("non-exhaustive match: no arm matched value")