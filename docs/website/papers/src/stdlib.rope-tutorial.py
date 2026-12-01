# stdlib.rope Tutorial: Efficient Text Manipulation Without Flattening

## Introduction
The `rope` module provides an efficient, immutable data structure for text manipulation. This tutorial demonstrates core operations: building a rope, inserting/deleting text, splitting, substring extraction, and conversion to a string.

## Example Usage
```python
from lateralus_lang.stdlib import rope

# 1. Create a rope from a string
text = rope.Rope("Hello, world!")

# 2. Insert text at position 5
text = text.insert(5, " beautiful")
assert str(text) == "Hello, beautiful world!"

# 3. Delete characters from position 5-15
text = text.delete(5, 15)
assert str(text) == "Hello, world!"

# 4. Split at a boundary (position 5)
left, right = text.split(5)
assert str(left) == "Hello,"
assert str(right) == " world!"

# 5. Extract substring (positions 0-5)
substring = text.substring(0, 5)
assert str(substring) == "Hello"

# 6. Convert back to a string
assert str(text) == "Hello, world!"
```

## Regression Test
```python
def test_rope_operations():
    # Test case from tutorial
    text = rope.Rope("Hello, world!")
    text = text.insert(5, " beautiful")
    assert str(text) == "Hello, beautiful world!"
    
    text = text.delete(5, 15)
    assert str(text) == "Hello, world!"
    
    left, right = text.split(5)
    assert str(left) == "Hello,"
    assert str(right) == " world!"
    
    substring = text.substring(0, 5)
    assert str(substring) == "Hello"
    
    assert str(text) == "Hello, world!"
    
    print("All rope operations tests passed!")

# Run the test
test_rope_operations()
```