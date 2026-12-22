"""Regression tests for configurable block brace placement."""
from lateralus_lang.formatter import FormatConfig, LateralusFormatter
from lateralus_lang.parser import parse


def test_next_line_places_function_brace_on_its_own_line():
    formatter = LateralusFormatter(FormatConfig(brace_style="next_line"))
    result = formatter.format("fn greet() {\n}\n")
    assert result == "fn greet()\n{\n}\n"
    assert formatter.format(result) == result
    parse(result)


def test_next_line_places_control_flow_brace_on_its_own_line():
    formatter = LateralusFormatter(FormatConfig(brace_style="next_line"))
    result = formatter.format("if true {\n}\n")
    assert result == "if true\n{\n}\n"
    parse(result)


def test_default_style_is_unchanged():
    source = "fn greet() {\n}\n"
    assert LateralusFormatter().format(source) == source


def test_collection_and_comment_braces_are_not_moved():
    formatter = LateralusFormatter(FormatConfig(brace_style="next_line"))
    assert formatter.format("let data = {\n}\n") == "let data = {\n}\n"
    assert formatter.format("// fn greet() {\n") == "// fn greet() {\n"


def test_next_line_preserves_parseable_return_before_block_close():
    formatter = LateralusFormatter(FormatConfig(brace_style="next_line"))
    source = "fn answer() {\n    return 42\n}\n"
    result = formatter.format(source)
    assert "return 42," not in result
    assert formatter.format(result) == result
    parse(result)


def test_default_style_does_not_add_commas_to_statements():
    formatter = LateralusFormatter()
    source = "fn answer() {\n    return 42\n}\n"
    result = formatter.format(source)
    assert "return 42," not in result
    parse(result)
