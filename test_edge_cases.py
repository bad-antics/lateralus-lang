from lateralus_lang.formatter import FormatConfig, LateralusFormatter

# Test 1: Original bug reproduction
print("Test 1: Original bug (gap=3)")
fmt = LateralusFormatter(FormatConfig(blank_lines_between_functions=3))
actual = fmt.format("fn a() {}\nfn b() {}\n")
expected = "fn a() {}\n\n\n\nfn b() {}\n"
assert actual == expected, f"Expected {repr(expected)}, got {repr(actual)}"
print("✓ Pass")

# Test 2: Gap=5
print("\nTest 2: Gap=5")
fmt = LateralusFormatter(FormatConfig(blank_lines_between_functions=5))
actual = fmt.format("fn a() {}\nfn b() {}\n")
expected = "fn a() {}\n\n\n\n\n\nfn b() {}\n"
assert actual == expected, f"Expected {repr(expected)}, got {repr(actual)}"
print("✓ Pass")

# Test 3: Gap=0
print("\nTest 3: Gap=0")
fmt = LateralusFormatter(FormatConfig(blank_lines_between_functions=0))
actual = fmt.format("fn a() {}\nfn b() {}\n")
expected = "fn a() {}\nfn b() {}\n"
assert actual == expected, f"Expected {repr(expected)}, got {repr(actual)}"
print("✓ Pass")

# Test 4: Gap=1 (default)
print("\nTest 4: Gap=1 (default)")
fmt = LateralusFormatter(FormatConfig(blank_lines_between_functions=1))
actual = fmt.format("fn a() {}\nfn b() {}\n")
expected = "fn a() {}\n\nfn b() {}\n"
assert actual == expected, f"Expected {repr(expected)}, got {repr(actual)}"
print("✓ Pass")

# Test 5: Multiline functions
print("\nTest 5: Multiline functions with gap=3")
fmt = LateralusFormatter(FormatConfig(blank_lines_between_functions=3))
actual = fmt.format("fn a() {\n}\nfn b() {\n}\n")
expected = "fn a() {\n}\n\n\n\nfn b() {\n}\n"
assert actual == expected, f"Expected {repr(expected)}, got {repr(actual)}"
print("✓ Pass")

# Test 6: Non-function statements should still be capped at 2
print("\nTest 6: Non-function statements capped at 2")
fmt = LateralusFormatter(FormatConfig(blank_lines_between_functions=5))
actual = fmt.format("let a = 1\n\n\n\n\nlet b = 2\n")
expected = "let a = 1\n\n\nlet b = 2\n"
assert actual == expected, f"Expected {repr(expected)}, got {repr(actual)}"
print("✓ Pass")

# Test 7: Idempotency - formatting twice should give same result
print("\nTest 7: Idempotency with gap=3")
fmt = LateralusFormatter(FormatConfig(blank_lines_between_functions=3))
source = "fn a() {}\nfn b() {}\n"
first = fmt.format(source)
second = fmt.format(first)
assert first == second, f"Not idempotent: {repr(first)} != {repr(second)}"
print("✓ Pass")

# Test 8: Struct/enum/impl blocks
print("\nTest 8: Struct blocks with gap=3")
fmt = LateralusFormatter(FormatConfig(blank_lines_between_functions=3))
actual = fmt.format("struct A {}\nstruct B {}\n")
expected = "struct A {}\n\n\n\nstruct B {}\n"
assert actual == expected, f"Expected {repr(expected)}, got {repr(actual)}"
print("✓ Pass")

print("\n✅ All edge case tests passed!")
