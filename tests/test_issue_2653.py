from lateralus_lang.formatter import FormatConfig, LateralusFormatter
from lateralus_lang.parser import parse

def test_next_line_brace_style_formats_statement_blocks():
    source = 'fn greet() {\n    if true {\n        println("hello")\n    }\n}\n'
    formatter = LateralusFormatter(FormatConfig(brace_style="next_line"))
    result = formatter.format(source)
    assert result == 'fn greet()\n{\n    if true\n    {\n        println("hello")\n    }\n}\n'
    assert formatter.format(result) == result
    parse(result)
