"""
Lateralus Language Query Engine (LQL)
Provides SQL-like querying capabilities over nested dictionary/JSON structures.
"""

import re
from typing import Any, Dict, List, Union


def _get_nested_field(obj: Any, path: str) -> Any:
    """
    Retrieve a nested field from an object/dictionary using dot notation.
    e.g., _get_nested_field({"city": {"region": "west"}}, "city.region") -> "west"
    """
    parts = path.split(".")
    current = obj
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def lql(query: str, data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Execute an LQL (Lateralus Query Language) query against a data dictionary.
    Supports SELECT, FROM, WHERE, GROUP BY, and COUNT(*).
    """
    # Normalize query whitespace
    query = " ".join(query.split())

    # Basic parse of SELECT ... FROM ... [WHERE ...] [GROUP BY ...]
    # Example: SELECT city.region FROM data GROUP BY city.region
    # Example: SELECT COUNT(*) AS n FROM data GROUP BY city.region

    # Extract FROM source
    from_match = re.search(r"\bFROM\s+([a-zA-Z0-9_.]+)", query, re.IGNORECASE)
    if not from_match:
        raise ValueError("LQL query must contain a FROM clause")
    
    source_key = from_match.group(1)
    rows = _get_nested_field(data, source_key)
    if not isinstance(rows, list):
        rows = [rows] if rows is not None else []

    # Check for GROUP BY
    group_by_match = re.search(r"\bGROUP\s+BY\s+([a-zA-Z0-9_.]+)", query, re.IGNORECASE)
    
    # Check for SELECT columns / aggregates
    select_match = re.search(r"SELECT\s+(.*?)\s+FROM", query, re.IGNORECASE)
    if not select_match:
        raise ValueError("LQL query must contain a SELECT clause")
    
    select_clause = select_match.group(1).strip()

    if group_by_match:
        group_field = group_by_match.group(1).strip()
        
        # Group rows by the resolved nested value of group_field
        groups: Dict[Any, List[Dict[str, Any]]] = {}
        for row in rows:
            val = _get_nested_field(row, group_field)
            if val not in groups:
                groups[val] = []
            groups[val].append(row)

        # Parse aggregate or projected columns
        # e.g., SELECT COUNT(*) AS n, city.region OR SELECT city.region, COUNT(*) AS n
        is_count_star = "COUNT(*)" in select_clause.upper()
        alias_match = re.search(r"AS\s+([a-zA-Z0-9_]+)", select_clause, re.IGNORECASE)
        count_alias = alias_match.group(1) if alias_match else "count"

        result_rows = []
        for val, group_rows in groups.items():
            res_row = {}
            # Populate the group-by field projection using the exact field name requested
            res_row[group_field] = val
            
            if is_count_star:
                res_row[count_alias] = len(group_rows)
            
            result_rows.append(res_row)

        return result_rows

    else:
        # Standard projection without GROUP BY
        # e.g., SELECT city.region FROM data
        fields = [f.strip() for f in select_clause.split(",")]
        result_rows = []
        for row in rows:
            res_row = {}
            for field in fields:
                res_row[field] = _get_nested_field(row, field)
            result_rows.append(res_row)

        return result_rows