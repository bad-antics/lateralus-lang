import re

def parse_lql_in_clause(clause_str):
    """
    Parses an LQL IN clause value list, correctly respecting quoted strings
    that may contain commas.
    """
    # Simple state machine / regex scanner to split by comma outside of quotes
    tokens = []
    current = []
    in_single_quote = False
    in_double_quote = False
    escape = False

    for char in clause_str:
        if escape:
            current.append(char)
            escape = False
            continue

        if char == '\\':
            escape = True
            current.append(char)
            continue

        if char == "'" and not in_double_quote:
            in_single_quote = not in_single_quote
            current.append(char)
            continue

        if char == '"' and not in_single_quote:
            in_double_quote = not in_double_quote
            current.append(char)
            continue

        if char == ',' and not in_single_quote and not in_double_quote:
            tokens.append("".join(current).strip())
            current = []
            continue

        current.append(char)

    if current:
        tokens.append("".join(current).strip())

    return [t for t in tokens if t]