"""
lateralus_lang/query_engine.py
LATERALUS Query Language (LQL) — SQL-like query interface over LATERALUS collections.

Exposes a fluent Python API that can be called from the LATERALUS runtime:
    select("name", "age").from_(users).where(lambda r: r["age"] > 18).order_by("name").limit(10)

Also provides a string-based LQL parser so `.ltl` programs can write:
    lql("SELECT name, age FROM users WHERE age > 18 ORDER BY name LIMIT 10")
"""

from __future__ import annotations

import operator
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Iterator, Optional, Union

# ---------------------------------------------------------------------------
# Type aliases
# ---------------------------------------------------------------------------
Record = dict[str, Any]
Collection = list[Record]
Predicate = Callable[[Record], bool]
Key = Union[str, Callable[[Record], Any]]


# ---------------------------------------------------------------------------
# Helper functions for field resolution
# ---------------------------------------------------------------------------

def _get_field_value(record: Record, key: Key) -> Any:
    """
    Retrieves a field value from a record, supporting dotted paths for string keys
    (e.g., 'line.qty' -> record['line']['qty']) or callable accessors.
    """
    if callable(key):
        try:
            return key(record)
        except (KeyError, TypeError, IndexError):
            return None
    if isinstance(key, str):
        parts = key.split(".")
        curr: Any = record
        for part in parts:
            if isinstance(curr, dict) and part in curr:
                curr = curr[part]
            else:
                return None
        return curr
    return None


# ---------------------------------------------------------------------------
# Aggregation functions
# ---------------------------------------------------------------------------

def _agg_count(rows: list[Any]) -> int:
    return len(rows)

def _agg_sum(rows: list[Any]) -> Any:
    return sum(rows) if rows else 0

def _agg_avg(rows: list[Any]) -> float:
    return sum(rows) / len(rows) if rows else 0.0

def _agg_min(rows: list[Any]) -> Any:
    return min(rows) if rows else None

def _agg_max(rows: list[Any]) -> Any:
    return max(rows) if rows else None

def _agg_first(rows: list[Any]) -> Any:
    return rows[0] if rows else None

def _agg_last(rows: list[Any]) -> Any:
    return rows[-1] if rows else None

def _agg_collect(rows: list[Any]) -> list[Any]:
    return rows

AGG_FUNCTIONS: dict[str, Callable] = {
    "count": _agg_count,
    "sum":   _agg_sum,
    "avg":   _agg_avg,
    "mean":  _agg_avg,
    "min":   _agg_min,
    "max":   _agg_max,
    "first": _agg_first,
    "last":  _agg_last,
    "collect": _agg_collect,
}


# ---------------------------------------------------------------------------
# Join helpers
# ---------------------------------------------------------------------------

@dataclass
class JoinClause:
    right: Collection
    on_left: str
    on_right: str
    kind: str = "inner"  # inner | left | right | cross


@dataclass
class LambdaJoinClause:
    right: Collection
    condition: Callable[[Record, Record], bool]
    kind: str = "inner"


# ---------------------------------------------------------------------------
# Query builder
# ---------------------------------------------------------------------------

class Query:
    """
    Fluent LQL query builder.

    Usage:
        result = (Query()
            .from_(records)
            .where(lambda r: r["score"] >= 90)
            .select("name", "score")
            .order_by("score", descending=True)
            .limit(5)
            .execute())
    """

    def __init__(self) -> None:
        self._source: Collection = []
        self._columns: list = []          # [] means all
        self._where_preds: list[Predicate] = []
        self._order_by_keys: list[tuple[Key, bool]] = []
        self._limit_count: Optional[int] = None
        self._offset_val: Optional[int] = None
        self._group_by_keys: list[Key] = []
        self._aggregations: list[tuple[str, str, Key]] = []  # (alias, func_name, key)
        self._distinct: bool = False
        self._joins: list[Union[JoinClause, LambdaJoinClause]] = []
        self._uniques: list[str] = []

    def from_(self, source: Iterable[Record]) -> Query:
        self._source = list(source)
        return self

    def select(self, *columns: Union[str, Callable[[Record], Any]]) -> Query:
        self._columns = list(columns)
        return self

    def where(self, predicate: Predicate) -> Query:
        self._where_preds.append(predicate)
        return self

    def order_by(self, key: Key, descending: bool = False) -> Query:
        self._order_by_keys.append((key, descending))
        return self

    def limit(self, count: int) -> Query:
        self._limit_count = count
        return self

    def offset(self, count: int) -> Query:
        self._offset_val = count
        return self

    def group_by(self, *keys: Key) -> Query:
        self._group_by_keys = list(keys)
        return self

    def aggregate(self, alias: str, func_name: str, key: Key) -> Query:
        self._aggregations.append((alias, func_name, key))
        return self

    def distinct(self) -> Query:
        self._distinct = True
        return self

    def join(self, right: Iterable[Record], on_left: str, on_right: str, kind: str = "inner") -> Query:
        self._joins.append(JoinClause(list(right), on_left, on_right, kind))
        return self

    def join_on(self, right: Iterable[Record], condition: Callable[[Record, Record], bool], kind: str = "inner") -> Query:
        self._joins.append(LambdaJoinClause(list(right), condition, kind))
        return self

    def pluck(self, key: Key) -> list[Any]:
        """Execute query and extract a single field/key from each resulting row."""
        rows = self.execute()
        return [_get_field_value(r, key) for r in rows]

    def sum_as(self, key: Key, alias: str = "total") -> Query:
        return self.aggregate(alias, "sum", key)

    def count(self) -> int:
        return len(self.execute())

    def _resolve_key(self, record: Record, key: Key) -> Any:
        return _get_field_value(record, key)

    def execute(self) -> Collection:
        rows = list(self._source)

        # 1. Joins
        for join in self._joins:
            new_rows = []
            if isinstance(join, JoinClause):
                for l_row in rows:
                    matched = False
                    l_val = _get_field_value(l_row, join.on_left)
                    for r_row in join.right:
                        r_val = _get_field_value(r_row, join.on_right)
                        if l_val == r_val:
                            matched = True
                            new_rows.append({**l_row, **r_row})
                    if not matched and join.kind in ("left", "outer"):
                        new_rows.append({**l_row})
            elif isinstance(join, LambdaJoinClause):
                for l_row in rows:
                    matched = False
                    for r_row in join.right:
                        if join.condition(l_row, r_row):
                            matched = True
                            new_rows.append({**l_row, **r_row})
                    if not matched and join.kind in ("left", "outer"):
                        new_rows.append({**l_row})
            rows = new_rows

        # 2. Where filters
        for pred in self._where_preds:
            rows = [r for r in rows if pred(r)]

        # 3. Group by & Aggregations
        if self._group_by_keys or self._aggregations:
            if self._group_by_keys:
                groups: dict[tuple, list[Record]] = {}
                for r in rows:
                    g_key = tuple(_get_field_value(r, k) for k in self._group_by_keys)
                    groups.setdefault(g_key, []).append(r)
                
                result_rows = []
                for g_key, g_rows in groups.items():
                    out_row: Record = {}
                    for i, k in enumerate(self._group_by_keys):
                        if isinstance(k, str):
                            out_row[k] = g_key[i]
                        else:
                            out_row[f"group_{i}"] = g_key[i]
                    for alias, func_name, key in self._aggregations:
                        fn = AGG_FUNCTIONS.get(func_name, _agg_count)
                        vals = [_get_field_value(gr, key) for gr in g_rows]
                        out_row[alias] = fn(vals)
                    result_rows.append(out_row)
                rows = result_rows
            elif self._aggregations:
                out_row = {}
                for alias, func_name, key in self._aggregations:
                    fn = AGG_FUNCTIONS.get(func_name, _agg_count)
                    vals = [_get_field_value(r, key) for r in rows]
                    out_row[alias] = fn(vals)
                rows = [out_row]

        # 4. Select / Projection
        if self._columns:
            projected_rows = []
            for r in rows:
                new_r: Record = {}
                for col in self._columns:
                    if callable(col):
                        res = col(r)
                        if isinstance(res, dict):
                            new_r.update(res)
                        else:
                            new_r["result"] = res
                    elif isinstance(col, str):
                        # Support dotted paths in select, storing under the full dotted key or leaf name
                        val = _get_field_value(r, col)
                        # If the record already has the exact key (e.g. from prior projection), use it directly
                        if col in r:
                            new_r[col] = r[col]
                        else:
                            new_r[col] = val
                    else:
                        pass
                projected_rows.append(new_r)
            rows = projected_rows

        # 5. Order by
        for key, descending in self._order_by_keys:
            rows.sort(key=lambda r: _get_field_value(r, key) if _get_field_value(r, key) is not None else "", reverse=descending)

        # 6. Distinct
        if self._distinct:
            seen = set()
            unique_rows = []
            for r in rows:
                t = tuple(sorted((k, str(v)) for k, v in r.items()))
                if t not in seen:
                    seen.add(t)
                    unique_rows.append(r)
            rows = unique_rows

        # 7. Offset & Limit
        if self._offset_val is not None:
            rows = rows[self._offset_val:]
        if self._limit_count is not None:
            rows = rows[:self._limit_count]

        return rows


# ---------------------------------------------------------------------------
# LQL String Parser & Interpreter
# ---------------------------------------------------------------------------

def parse_lql(query_str: str) -> Query:
    """
    Very lightweight LQL parser supporting basic SELECT ... FROM ... WHERE ... ORDER BY ... LIMIT ...
    """
    q = Query()
    s = query_str.strip()

    # Normalize whitespace
    s_norm = re.sub(r'\s+', ' ', s)

    # Simple regex extraction for clauses
    # SELECT cols FROM source [WHERE cond] [ORDER BY col [DESC]] [LIMIT n] [OFFSET n]
    match = re.match(r'(?i)^SELECT\s+(.+?)\s+FROM\s+([^\s]+)(?:\s+WHERE\s+(.+?))?(?:\s+ORDER\s+BY\s+([^\s]+)(?:\s+(DESC|ASC))?)?(?:\s+LIMIT\s+(\d+))?(?:\s+OFFSET\s+(\d+))?$', s_norm)
    if not match:
        raise ValueError(f"Invalid or unsupported LQL query syntax: {query_str}")

    cols_str, from_str, where_str, order_col, order_dir, limit_str, offset_str = match.groups()

    # Columns
    cols = [c.strip() for c in cols_str.split(',')]
    q.select(*cols)

    # Source (placeholder, real use would look up from environment/context)
    # For now, from_str is treated as a collection name reference or variable.
    # In practice, callers use fluent API or pass resolved collections.

    # Where
    if where_str:
        # Very basic equality / comparison parser
        comp_match = re.match(r'([a-zA-Z0-9_.]+)\s*([=<>!]+)\s*(.+)', where_str)
        if comp_match:
            field, op_str, val_str = comp_match.groups()
            val_str = val_str.strip()
            # Try numeric
            try:
                if '.' in val_str:
                    val: Any = float(val_str)
                else:
                    val = int(val_str)
            except ValueError:
                # String literal check
                if (val_str.startswith("'") and val_str.endswith("'")) or (val_str.startswith('"') and val_str.endswith('"')):
                    val = val_str[1:-1]
                elif val_str.lower() == 'true':
                    val = True
                elif val_str.lower() == 'false':
                    val = False
                else:
                    val = val_str

            op_map = {
                '=': operator.eq,
                '==': operator.eq,
                '!=': operator.ne,
                '<>': operator.ne,
                '<': operator.lt,
                '<=': operator.le,
                '>': operator.gt,
                '>=': operator.ge,
            }
            py_op = op_map.get(op_str, operator.eq)
            q.where(lambda r, f=field, o=py_op, v=val: o(_get_field_value(r, f), v))

    # Order by
    if order_col:
        desc = order_dir and order_dir.upper() == 'DESC'
        q.order_by(order_col, descending=desc)

    # Limit / Offset
    if limit_str:
        q.limit(int(limit_str))
    if offset_str:
        q.offset(int(offset_str))

    return q


def lql(query_str: str, context: Optional[dict[str, Any]] = None) -> Any:
    """
    Execute an LQL string against a context dictionary containing collections.
    """
    query = parse_lql(query_str)
    # Extract table/collection name from source in SELECT ... FROM table ...
    match = re.search(r'(?i)\bFROM\s+([^\s]+)', query_str)
    if match and context:
        tbl_name = match.group(1)
        if tbl_name in context:
            query.from_(context[tbl_name])
    return query.execute()


def get_query_builtins() -> dict[str, Callable]:
    return {
        "Query": Query,
        "lql": lql,
        "parse_lql": parse_lql,
    }