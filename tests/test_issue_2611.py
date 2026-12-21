from lateralus_lang.linter import LateralusLinter

def test_empty_block_warning_skips_empty_maps():
    source = "let orders = {}\nif ready { }\nreturn {}\nlet rows = {\t}"
    issues = LateralusLinter().lint(source).issues
    assert [issue.line for issue in issues if issue.rule == "empty-block"] == [2]
