#!/usr/bin/env python3
"""Test script to verify the fix for issue #2537"""

import runpy
lql = runpy.run_path("lateralus_lang/query_engine.py")["lql"]
data = {"sales": [{"amount": 2, "ref": "A"}, {"amount": 3, "ref": "B"}]}

print("Testing aggregate functions with whitespace inside parentheses...")
print()

# Test SUM without spaces (should work)
result1 = lql("SELECT SUM(amount) AS n FROM sales", data)
print(f"SUM(amount) AS n: {result1}")
assert result1 == [{'n': 5}], f"Expected [{{'n': 5}}], got {result1}"

# Test SUM with spaces (was broken, should now work)
result2 = lql("SELECT SUM( amount ) AS n FROM sales", data)
print(f"SUM( amount ) AS n: {result2}")
assert result2 == [{'n': 5}], f"Expected [{{'n': 5}}], got {result2}"

# Test COUNT with spaces (was broken, should now work)
result3 = lql("SELECT COUNT( * ) AS n FROM sales", data)
print(f"COUNT( * ) AS n: {result3}")
assert result3 == [{'n': 2}], f"Expected [{{'n': 2}}], got {result3}"

# Test COUNT without spaces (should work)
result4 = lql("SELECT COUNT(*) AS n FROM sales", data)
print(f"COUNT(*) AS n: {result4}")
assert result4 == [{'n': 2}], f"Expected [{{'n': 2}}], got {result4}"

# Test AVG with spaces
result5 = lql("SELECT AVG( amount ) AS n FROM sales", data)
print(f"AVG( amount ) AS n: {result5}")
assert result5 == [{'n': 2.5}], f"Expected [{{'n': 2.5}}], got {result5}"

# Test MIN with spaces
result6 = lql("SELECT MIN( amount ) AS n FROM sales", data)
print(f"MIN( amount ) AS n: {result6}")
assert result6 == [{'n': 2}], f"Expected [{{'n': 2}}], got {result6}"

# Test MAX with spaces
result7 = lql("SELECT MAX( amount ) AS n FROM sales", data)
print(f"MAX( amount ) AS n: {result7}")
assert result7 == [{'n': 3}], f"Expected [{{'n': 3}}], got {result7}"

print()
print("✓ All tests passed!")
