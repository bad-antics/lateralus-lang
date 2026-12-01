import re

def _parse_condition(condition_str: str):
    """
    Parses a query condition string into a callable predicate function.
    Quote-aware split on ' AND '.
    """
    if not condition_str or not condition_str.strip():
        return lambda record: True

    # Split by ' AND ' while respecting quoted strings (single or double quotes)
    parts = []
    current_part = []
    in_quote = None
    i = 0
    s = condition_str.strip()
    
    while i < len(s):
        char = s[i]
        if in_quote:
            current_part.append(char)
            if char == in_quote:
                # Check for escaped quotes if necessary, but standard simple quote toggle works here
                in_quote = None
            i += 1
        else:
            if char in ("'", '"'):
                in_quote = char
                current_part.append(char)
                i += 1
            elif s[i:i+5].upper() == ' AND ':
                parts.append("".join(current_part).strip())
                current_part = []
                i += 5
            else:
                current_part.append(char)
                i += 1
    if current_part:
        parts.append("".join(current_part).strip())

    predicates = []
    for part in parts:
        if not part:
            continue
        predicates.append(_compile_single_predicate(part))

    return lambda record: all(p(record) for p in predicates)

def _compile_single_predicate(predicate_str: str):
    """
    Compiles a single equality or comparison predicate (e.g. name == 'SALT AND PEPPER').
    """
    predicate_str = predicate_str.strip()
    # Support '==' or '='
    for op in ['==', '!=', '>=', '<=', '>', '<']:
        if op in predicate_str:
            left, right = predicate_str.split(op, 1)
            left = left.strip()
            right = right.strip()
            
            # Unquote right if it's a string literal
            if (right.startswith("'") and right.endswith("'")) or (right.startswith('"') and right.endswith('"')):
                right_val = right[1:-1]
            elif right.isdigit():
                right_val = int(right)
            else:
                try:
                    right_val = float(right)
                except ValueError:
                    right_val = right

            if op == '==':
                return lambda rec, l=left, r=right_val: rec.get(l) == r
            elif op == '!=':
                return lambda rec, l=left, r=right_val: rec.get(l) != r
            elif op == '>=':
                return lambda rec, l=left, r=right_val: rec.get(l) >= r
            elif op == '<=':
                return lambda rec, l=left, r=right_val: rec.get(l) <= r
            elif op == '>':
                return lambda rec, l=left, r=right_val: rec.get(l) > r
            elif op == '<':
                return lambda rec, l=left, r=right_val: rec.get(l) < r

    # Fallback truthy check on the field or expression
    return lambda rec, p=predicate_str: bool(rec.get(p, True))