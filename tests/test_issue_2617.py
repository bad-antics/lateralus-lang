from lateralus_lang.linter import LateralusLinter

def test_only_bare_literal_conditions_are_reported():
    source = "if false || flag { pass }\nif true && flag { pass }\nif false { pass }"
    issues = LateralusLinter().lint(source).issues
    assert [issue.line for issue in issues if issue.rule == "constant-condition"] == [3]
