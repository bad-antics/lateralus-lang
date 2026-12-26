from lateralus_lang.linter import LateralusLinter


def test_var_keyword_flags_spaces_and_tabs():
    for separator in (" ", "\t"):
        result = LateralusLinter().lint(f"var{separator}x = 42\n")
        use_let = [issue for issue in result.issues if issue.rule == "use-let"]
        assert len(use_let) == 1


def test_var_keyword_does_not_match_longer_identifier():
    result = LateralusLinter().lint("variant x = 42\n")
    assert not any(issue.rule == "use-let" for issue in result.issues)
