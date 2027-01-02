from lateralus_lang.query_engine import Query

rows = [{"id": "A", "score": 2}, {"id": "B", "score": 9}]

def top(*cols):
    return (Query().from_(rows).order_by_desc("score")
            .select(*cols).limit(1).execute())

print("Test 1: String projection")
result1 = top("id")
print(result1)
assert result1 == [{"id": "B"}], f"Expected [{'id': 'B'}], got {result1}"

print("\nTest 2: Callable projection")
result2 = top(lambda r: {"id": r["id"]})
print(result2)
assert result2 == [{"id": "B"}], f"Expected [{'id': 'B'}], got {result2}"

print("\nTest 3: Empty lambda control")
result3 = (Query().from_(rows).order_by_desc("score")
           .select("id", lambda r: {}).limit(1).execute())
print(result3)
assert result3 == [{"id": "B"}], f"Expected [{'id': 'B'}], got {result3}"

print("\n✓ All tests passed!")
