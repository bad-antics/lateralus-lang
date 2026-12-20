from typing import Any, Dict, List, Optional

def _safe_sort_key(item: Dict[str, Any], field: str) -> Any:
    """Generate a safe sort key that handles null/None values without raising TypeError."""
    val = item.get(field)
    if val is None:
        # Return a sentinel tuple or value representing null (sorting them to the bottom or top)
        # Using a tuple (1, None) for nulls ensures they don't crash comparisons with numbers/strings.
        return (1, 0)
    return (0, val)

def execute_order_by(rows: List[Dict[str, Any]], field: str, descending: bool = False) -> List[Dict[str, Any]]:
    """Execute ORDER BY clause on LQL result rows, robust against null/None values."""
    return sorted(
        rows,
        key=lambda row: _safe_sort_key(row, field),
        reverse=descending
    )