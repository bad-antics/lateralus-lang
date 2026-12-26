from lateralus_lang.query_engine import lql, parse_lql

ctx = {"items": [{"id": 1, "price": 9}, {"id": 2, "price": 12}]}
query = "SELECT id FROM items WHERE price >= 10\nAND id == 2"

print("Testing WHERE clause extraction:")
parsed = parse_lql(query)
print(f"where_clause: {repr(parsed.where_clause)}")

print("\nTesting query execution:")
result = lql(query, ctx)
print(f"result: {result}")

print("\nRunning assertion:")
assert result == [{"id": 2}], f"Expected [{{'id': 2}}], got {result}"
print("✓ Assertion passed!")
