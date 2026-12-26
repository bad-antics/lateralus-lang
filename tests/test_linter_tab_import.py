from lateralus_lang.linter import LateralusLinter


def test_tab_separated_import_is_checked_for_usage():
    unused = LateralusLinter().lint("import\tmath\n").issues
    assert [issue.rule for issue in unused] == ["unused-import"]

    used = LateralusLinter().lint("import\tmath\nprintln(math.sqrt(4))\n").issues
    assert all(issue.rule != "unused-import" for issue in used)
