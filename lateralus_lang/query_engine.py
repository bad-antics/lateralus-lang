def parse_lql(lql_string: str) -> LQLStatement:
    """Parse a Lateralus Query Language (LQL) string into an LQLStatement."""
    import re

    # Basic normalization
    lql_string = lql_string.strip()

    # Extract clauses using regex
    # SELECT <fields> FROM <table_or_collection> [WHERE <condition>] [ORDER BY <order>] [LIMIT <limit>]
    select_match = re.search(r"^SELECT\s+(.+?)\s+FROM\s+([a-zA-Z_][a-zA-Z0-9_]*)", lql_string, re.IGNORECASE)
    if not select_match:
        raise ValueError(f"Invalid LQL query: {lql_string}")

    fields_str = select_match.group(1)
    table_name = select_match.group(2)

    fields = [f.strip() for f in fields_str.split(",")]

    # Optional WHERE clause
    where_clause = None
    where_match = re.search(r"\bWHERE\s+(.+?)(?=\bORDER\s+BY\b|\bLIMIT\b|$)", lql_string, re.IGNORECASE)
    if where_match:
        where_clause = where_match.group(1).strip()

    # Optional ORDER BY clause
    order_by = []
    order_match = re.search(r"\bORDER\s+BY\s+(.+?)(?=\bLIMIT\b|$)", lql_string, re.IGNORECASE)
    if order_match:
        for part in order_match.group(1).split(","):
            part = part.strip()
            direction_match = re.search(r'\s+(ASC|DESC)$', part, re.IGNORECASE)
            if direction_match:
                direction = direction_match.group(1).upper() == "ASC"
                key = re.sub(r'\s+(ASC|DESC)$', '', part, flags=re.IGNORECASE).strip()
            else:
                direction = True  # Default ASC
                key = part
            order_by.append((key, direction))

    # Optional LIMIT clause
    limit_val = None
    limit_match = re.search(r"\bLIMIT\s+(\d+)", lql_string, re.IGNORECASE)
    if limit_match:
        limit_val = int(limit_match.group(1))

    return LQLStatement(
        table=table_name,
        fields=fields,
        where=where_clause,
        order_by=order_by,
        limit=limit_val
    )