# -*- coding: utf-8 -*-
"""
Lateralus Query Engine (LQL)
Provides SQL-like querying capabilities over collections of dictionaries.
"""

import re
from typing import Any, Dict, List, Optional, Union


def _get_field(obj: Any, field_path: str) -> Any:
    """Retrieve a nested field from an object/dict using dot notation."""
    parts = field_path.split(".")
    curr = obj
    for p in parts:
        if isinstance(curr, dict):
            if p in curr:
                curr = curr[p]
            else:
                return None
        elif hasattr(curr, p):
            curr = getattr(curr, p)
        else:
            return None
    return curr


class Query:
    """Fluent query builder for LQL."""

    def __init__(self, data: List[Dict[str, Any]], table_name: str = "t"):
        self.data = data
        self.table_name = table_name
        self.selected_fields: Optional[List[str]] = None
        self.where_predicate: Optional[str] = None

    def select(self, *fields: str) -> "Query":
        self.selected_fields = list(fields)
        return self

    def where(self, predicate: str) -> "Query":
        self.where_predicate = predicate
        return self

    def execute(self) -> List[Dict[str, Any]]:
        result = []
        for row in self.data:
            if self.where_predicate:
                if not _evaluate_condition(row, self.where_predicate):
                    continue

            if self.selected_fields:
                projected = {}
                for f in self.selected_fields:
                    # Support dotted field projection as well
                    val = _get_field(row, f)
                    # If f has dots, put it in the dict appropriately or flat?
                    # Standard LQL flattens or keeps last part depending on convention.
                    # Let's support basic key or last part, or full dotted key.
                    # Usually, project under the last identifier or exact path.
                    parts = f.split(".")
                    projected[parts[-1]] = val
                result.append(projected)
            else:
                result.append(row)
        return result


def _evaluate_condition(row: Dict[str, Any], condition: str) -> bool:
    """Evaluate a WHERE clause condition against a single row."""
    cond = condition.strip()
    
    # Check for IS NULL
    match_null = re.match(r"^(\w+(?:\.\w+)*)\s+IS\s+NULL$", cond, re.IGNORECASE)
    if match_null:
        field = match_null.group(1)
        val = _get_field(row, field)
        return val is None

    # Check for IS NOT NULL
    match_not_null = re.match(r"^(\w+(?:\.\w+)*)\s+IS\s+NOT\s+NULL$", cond, re.IGNORECASE)
    if match_not_null:
        field = match_not_null.group(1)
        val = _get_field(row, field)
        return val is not None

    # Check for equality: field = value
    match_eq = re.match(r"^(\w+(?:\.\w+)*)\s*=\s*(.+)$", cond)
    if match_eq:
        field = match_eq.group(1)
        raw_val = match_eq.group(2).strip()
        val = _get_field(row, field)
        
        # Parse literal value
        target = _parse_literal(raw_val)
        return val == target

    # Fallback / generic evaluation if needed
    return True


def _parse_literal(raw: str) -> Any:
    """Parse a string literal into its Python equivalent."""
    if (raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"')):
        return raw[1:-1]
    if raw.lower() == "true":
        return True
    if raw.lower() == "false":
        return False
    if raw.lower() == "null" or raw.lower() == "none":
        return None
    try:
        if "." in raw:
            return float(raw)
        return int(raw)
    except ValueError:
        return raw


def lql(query_str: str, context: Optional[Dict[str, List[Dict[str, Any]]]] = None) -> List[Dict[str, Any]]:
    """Execute an LQL query string against a context dictionary of tables."""
    if context is None:
        context = {}

    # Very basic LQL parser: SELECT fields FROM table [WHERE condition]
    q_str = query_str.strip()
    
    # Simple regex to decompose SELECT ... FROM ... WHERE ...
    match = re.match(
        r"^SELECT\s+(.*?)\s+FROM\s+(\w+)(?:\s+WHERE\s+(.+))?$",
        q_str,
        re.IGNORECASE
    )
    if not match:
        raise ValueError(f"Invalid LQL query syntax: {query_str}")

    fields_part, table_name, where_part = match.groups()
    
    if table_name not in context:
        raise ValueError(f"Table not found in context: {table_name}")

    data = context[table_name]
    q = Query(data, table_name)

    if fields_part.strip() != "*":
        fields = [f.strip() for f in fields_part.split(",")]
        q.select(*fields)

    if where_part:
        q.where(where_part.strip())

    return q.execute()