from lateralus_lang.formatter import FormatConfig, LateralusFormatter
fmt = LateralusFormatter(FormatConfig(blank_lines_between_functions=3))
actual = fmt.format("fn a() {}\nfn b() {}\n")
print(repr(actual))
assert actual == "fn a() {}\n\n\n\nfn b() {}\n", f"Expected 4 newlines, got {repr(actual)}"
print("✓ Bug fixed!")
