import pytest

from lateralus_lang.linter import LateralusLinter


@pytest.mark.parametrize("prefix", ["", "pub "])
@pytest.mark.parametrize("annotation", ["", ": list"])
def test_mutable_default_reports_parameter_name(prefix, annotation):
    rule = "mutable-default"
    linter = LateralusLinter()
    source = f"{prefix}fn collect(items{annotation} = []) {{ return items }}"
    findings = [issue.message for issue in linter.lint(source).issues if issue.rule == rule]
    assert findings == ["Parameter 'items' has a mutable default value []"]
    source = f"{prefix}fn collect(items{annotation} = none) {{ return items }}"
    assert all(issue.rule != rule for issue in linter.lint(source).issues)
