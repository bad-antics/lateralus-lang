"""Regression tests for ltllint unused-import detection with tab-separated imports (#2924)."""
from lateralus_lang.linter import LateralusLinter


def rules(src):
    res = LateralusLinter().lint(src, "<test>")
    return [i.rule for i in res.issues]


def test_unused_import_space_and_tab_both_warn():
    assert "unused-import" in rules("import math\n")
    assert "unused-import" in rules("import\tmath\n")


def test_tabbed_import_still_reports_duplicate():
    found = rules("import\tmath\nimport math\n")
    assert "unused-import" in found
    assert "duplicate-import" in found


def test_tabbed_import_used_is_clean():
    found = rules("import\tmath\nprintln(math.sqrt(4))\n")
    assert "unused-import" not in found
