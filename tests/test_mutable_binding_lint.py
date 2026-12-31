from lateralus_lang.linter import LateralusLinter


def test_unused_variable_check_tracks_mutable_binding_names():
    source = "let mut used = 1\nprintln(used)\nlet\tmut\tunused = 2\n"
    messages = [
        issue.message for issue in LateralusLinter().lint(source).issues
        if issue.rule == "unused-variable"
    ]
    assert messages == ["Variable 'unused' is defined but never used"]
