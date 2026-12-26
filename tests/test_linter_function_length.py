from lateralus_lang.linter import LateralusLinter


def test_one_line_function_stops_at_its_closing_brace():
    body = "\n".join(f"let item_{i} = {i}" for i in range(51))
    source = "fn first() { return 1 }\nfn second() {\n" + body + "\n}\n"

    result = LateralusLinter(strict=True).lint(source, "example.ltl")
    function_length = [
        issue
        for issue in result.issues
        if issue.rule == "function-length" and issue.line == 1
    ]
    assert function_length == []
