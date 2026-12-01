import pytest
from lateralus_lang.formatter import LateralusFormatter, FormatConfig

def test_blank_lines_top_level_and_nested_blocks():
    src = """import foo

enum TopLevelEnum {
    A
}
fn foo() {
    // inner block
    enum InnerEnum {
        B
    }
    return 0
}
"""
    expected = """import foo

enum TopLevelEnum {
    A
}
fn foo() {
    // inner block
    enum InnerEnum {
        B
    }
    return 0
}
"""
    formatter = LateralusFormatter(FormatConfig(blank_lines_between_functions=1))
    formatted = formatter.format(src)
    assert formatted == expected