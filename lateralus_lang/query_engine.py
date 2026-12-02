"""Lateralus Query Engine (LQL) - Embedded SQL-like query engine for Python collections."""

import re
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple, Union


class Query:
    """Fluent query builder interface for querying Python collections."""

    def __init__(self, data: Optional[Iterable[Dict[str, Any]]] = None) -> None:
        self._data: Iterable[Dict[str, Any]] = data if data is not None else []
        self._where_predicates: List[Callable[[Dict[str, Any]], bool]] = []
        self._select_fields: Optional[List[str]] = None
        self._order_by_field: Optional[str] = None
        self._order_desc: bool = False
        self._limit_count: Optional[int] = None
        self._offset_count: Optional[int] = None

    def from_(self, data: Iterable[Dict[str, Any]]) -> "Query":
        """Set the data source for the query."""
        self._data = data
        return self

    def where(self, condition: str) -> "Query":
        """Add a WHERE condition string to the query."""
        pred = _parse_condition(condition)
        self._where_predicates.append(pred)
        return self

    def select(self, fields: Union[str, List[str]]) -> "Query":
        """Specify fields to select in the output."""
        if isinstance(fields, str):
            self._select_fields = [f.strip() for f in fields.split(",")]
        else:
            self._select_fields = list(fields)
        return self

    def order_by(self, field: str, desc: bool = False) -> "Query":
        """Specify sorting order by a given field."""
        self._order_by_field = field.strip()
        self._order_desc = desc
        return self

    def limit(self, count: int) -> "Query":
        """Limit the number of returned results."""
        self._limit_count = count
        return self

    def offset(self, count: int) -> "Query":
        """Skip a given number of results."""
        self._offset_count = count
        return self

    def execute(self) -> List[Dict[str, Any]]:
        """Execute the query and return the resulting list of dictionaries."""
        results = list(self._data)

        # Apply WHERE predicates
        for pred in self._where_predicates:
            results = [row for row in results if _safe_eval_pred(row, pred)]

        # Apply ORDER BY
        if self._order_by_field:
            field = self._order_by_field
            results.sort(
                key=lambda r: (r.get(field) is None, r.get(field)),
                reverse=self._order_desc,
            )

        # Apply OFFSET
        if self._offset_count is not None:
            results = results[self._offset_count:]

        # Apply LIMIT
        if self._limit_count is not None:
            results = results[:self._limit_count]

        # Apply SELECT projection
        if self._select_fields is not None:
            projected = []
            for row in results:
                new_row = {}
                for f in self._select_fields:
                    if f in row:
                        new_row[f] = row[f]
                projected.append(new_row)
            results = projected

        return results


def lql(query_str: str, context: Optional[Dict[str, Iterable[Dict[str, Any]]]] = None) -> List[Dict[str, Any]]:
    """Execute an LQL (Lateralus Query Language) string query.

    Example:
        lQL("SELECT id, name FROM users WHERE age >= 18", {"users": [...]})
    """
    if context is None:
        context = {}

    # Basic query parsing using regex
    q_stripped = query_str.strip()
    
    # Match SELECT ... FROM ... [WHERE ...] [ORDER BY ...] [LIMIT ...] [OFFSET ...]
    # Simple robust parser for LQL
    select_match = re.search(r'(?i)^\s*SELECT\s+(.+?)\s+FROM\s+([^\s;]+)', q_stripped)
    if not select_match:
        raise ValueError(f"Invalid LQL query syntax: {query_str}")

    fields_str = select_match.group(1).strip()
    table_name = select_match.group(2).strip()

    if table_name not in context:
        raise KeyError(f"Table/collection '{table_name}' not found in query context")

    q = Query(context[table_name])

    if fields_str != "*":
        q.select(fields_str)

    # Extract WHERE clause if present
    where_match = re.search(r'(?i)\s+WHERE\s+(.+?)(?=\s+(?:ORDER\s+BY|LIMIT|OFFSET)\b|$)', q_stripped, re.DOTALL)
    if where_match:
        where_clause = where_match.group(1).strip()
        # Handle multiple conditions joined by AND
        # Note: simplistic split by AND, robust condition parser will handle individual condition string
        # For full AND/OR support or individual conditions:
        conditions = _split_conditions(where_clause)
        for cond in conditions:
            if cond.strip():
                q.where(cond.strip())

    # Extract ORDER BY if present
    order_match = re.search(r'(?i)\s+ORDER\s+BY\s+([^\s;]+)(?:\s+(ASC|DESC))?', q_stripped)
    if order_match:
        field = order_match.group(1).strip()
        direction = (order_match.group(2) or "ASC").upper()
        q.order_by(field, desc=(direction == "DESC"))

    # Extract LIMIT if present
    limit_match = re.search(r'(?i)\s+LIMIT\s+(\d+)', q_stripped)
    if limit_match:
        q.limit(int(limit_match.group(1)))

    # Extract OFFSET if present
    offset_match = re.search(r'(?i)\s+OFFSET\s+(\d+)', q_stripped)
    if offset_match:
        q.offset(int(offset_match.group(1)))

    return q.execute()


def _split_conditions(where_clause: str) -> List[str]:
    """Split WHERE clause by unquoted AND operators."""
    conditions = []
    current: List[str] = []
    in_single_quote = False
    in_double_quote = False
    escaped = False
    
    i = 0
    upper_clause = where_clause.upper()
    while i < len(where_clause):
        char = where_clause[i]
        if escaped:
            current.append(char)
            escaped = False
            i += 1
            continue

        if char == '\\':
            escaped = True
            current.append(char)
            i += 1
            continue

        if char == "'" and not in_double_quote:
            in_single_quote = not in_single_quote
            current.append(char)
            i += 1
            continue

        if char == '"' and not in_single_quote:
            in_double_quote = not in_double_quote
            current.append(char)
            i += 1
            continue

        if not in_single_quote and not in_double_quote:
            # Check for AND keyword (case-insensitive)
            if upper_clause.startswith("AND", i) and (i == 0 or not upper_clause[i-1].isalnum()) and (i + 3 >= len(upper_clause) or not upper_clause[i+3].isalnum()):
                conditions.append("".join(current).strip())
                current = []
                i += 3
                continue

        current.append(char)
        i += 1

    if current:
        conditions.append("".join(current).strip())

    return conditions


def _parse_condition(condition: str) -> Callable[[Dict[str, Any]], bool]:
    """Parse a single condition string into a predicate function, respecting quoted literals."""
    cond_str = condition.strip()

    # Find the comparison operator outside of quoted strings
    operators = [">=", "<=", "!=", "<>", "==", "=", "LIKE", "IN"]
    # Sort operators by length descending to match longest first (e.g. >= before >)
    sorted_ops = sorted(operators, key=lambda o: len(o), reverse=True)

    op_found = None
    op_pos = -1

    in_single_quote = False
    in_double_quote = False
    escaped = False

    i = 0
    upper_cond = cond_str.upper()
    while i < len(cond_str):
        char = cond_str[i]
        if escaped:
            escaped = False
            i += 1
            continue

        if char == '\\':
            escaped = True
            i += 1
            continue

        if char == "'" and not in_double_quote:
            in_single_quote = not in_single_quote
            i += 1
            continue

        if char == '"' and not in_single_quote:
            in_double_quote = not in_double_quote
            i += 1
            continue

        if not in_single_quote and not in_double_quote:
            matched_op = None
            for op in sorted_ops:
                # Check if operator matches at position i
                if op.isalpha():
                    # Word operator like LIKE, IN (need word boundaries)
                    if upper_cond.startswith(op, i):
                        # Check word boundaries
                        before_ok = (i == 0 or not upper_cond[i-1].isalnum())
                        after_ok = (i + len(op) >= len(upper_cond) or not upper_cond[i+len(op)].isalnum())
                        if before_ok and after_ok:
                            matched_op = op
                            break
                else:
                    if cond_str.startswith(op, i):
                        matched_op = op
                        break
            if matched_op:
                op_found = matched_op
                op_pos = i
                break

        i += 1

    if not op_found:
        raise ValueError(f"Invalid condition expression (no comparison operator found): {cond_str}")

    field = cond_str[:op_pos].strip()
    right_expr = cond_str[op_pos + len(op_found):].strip()

    val = _parse_literal_or_field(right_expr)

    if op_found in ("==", "="):
        return lambda row: row.get(field) == (_eval_right(row, val))
    elif op_found in ("!=", "<>"):
        return lambda row: row.get(field) != (_eval_right(row, val))
    elif op_found == ">":
        return lambda row: row.get(field) > _eval_right(row, val)
    elif op_found == ">=":
        return lambda row: row.get(field) >= _eval_right(row, val)
    elif op_found == "<":
        return lambda row: row.get(field) < _eval_right(row, val)
    elif op_found == "<=":
        return lambda row: row.get(field) <= _eval_right(row, val)
    elif op_found == "LIKE":
        return lambda row: _eval_like(row.get(field), _eval_right(row, val))
    elif op_found == "IN":
        return lambda row: _eval_in(row.get(field), val)
    else:
        raise ValueError(f"Unsupported operator: {op_found}")


def _parse_literal_or_field(expr: str) -> Any:
    """Parse right-hand side expression (literal value, list, or field name)."""
    expr = expr.strip()
    # Check for IN tuple/list: e.g. ('a', 'b') or (1, 2)
    if expr.startswith("(") and expr.endswith(")"):
        inner = expr[1:-1].strip()
        if not inner:
            return []
        # Split elements respecting quotes
        items = []
        current: List[str] = []
        in_sq = False
        in_dq = False
        esc = False
        for ch in inner:
            if esc:
                current.append(ch)
                esc = False
                continue
            if ch == '\\':
                esc = True
                continue
            if ch == "'" and not in_dq:
                in_sq = not in_sq
                continue
            if ch == '"' and not in_sq:
                in_dq = not in_dq
                continue
            if ch == ',' and not in_sq and not in_dq:
                items.append("".join(current).strip())
                current = []
                continue
            current.append(ch)
        if current:
            items.append("".join(current).strip())
        return [_parse_literal_or_field(item) for item in items if item]

    # String literal
    if (expr.startswith("'") and expr.endswith("'")) or (expr.startswith('"') and expr.endswith('"')):
        return expr[1:-1]

    # Numeric literals
    if expr.lower() == "true":
        return True
    if expr.lower() == "false":
        return False
    if expr.lower() == "null" or expr.lower() == "none":
        return None

    try:
        if "." in expr:
            return float(expr)
        return int(expr)
    except ValueError:
        pass

    # Otherwise treat as field reference or identifier
    return {"__field_ref__": expr}


def _eval_right(row: Dict[str, Any], val: Any) -> Any:
    """Evaluate right-hand value, resolving field references if needed."""
    if isinstance(val, dict) and "__field_ref__" in val:
        return row.get(val["__field_ref__"])
    if isinstance(val, list):
        return [_eval_right(row, item) for item in val]
    return val


def _eval_like(field_val: Any, pattern: Any) -> bool:
    """Evaluate SQL LIKE pattern matching."""
    if not isinstance(field_val, str) or not isinstance(pattern, str):
        return False
    # Convert SQL LIKE pattern (% -> .*, _ -> .) to regex
    regex_pattern = "^" + re.escape(pattern).replace(r"\%", ".*").replace(r"\_", ".") + "$"
    return bool(re.match(regex_pattern, field_val))


def _eval_in(field_val: Any, val_list: Any) -> bool:
    """Evaluate IN operator."""
    evaluated_list = val_list if isinstance(val_list, list) else [val_list]
    return field_val in evaluated_list


def _safe_eval_pred(row: Dict[str, Any], pred: Callable[[Dict[str, Any]], bool]) -> bool:
    """Safely evaluate predicate, returning False on TypeError or comparison errors."""
    try:
        return bool(pred(row))
    except (TypeError, ValueError):
        return False