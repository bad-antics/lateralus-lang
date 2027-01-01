"""
tests/test_linter_pub_fn_unreachable.py — linter: unreachable code in `pub fn` (#3418)

Adding `pub` to a function used to make the unreachable-code warning on the
second `return` disappear, because the function-boundary check only entered a
function when the line started with `fn`. A `pub fn` is the same function, so
it must be tracked identically.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lateralus_lang.linter import LateralusLinter


def _unreachable_lines(src: str, strict: bool = False):
    return [
        i.line
        for i in LateralusLinter(strict=strict).lint(src).issues
        if i.rule == "unreachable-code"
    ]


class TestPubFnUnreachable:
    def test_plain_fn_reports_dead_return(self):
        code = "fn value() -> int {\n    return 1\n    return 2\n}\n"
        assert _unreachable_lines(code) == [3]

    def test_pub_fn_reports_dead_return(self):
        code = "pub fn value() -> int {\n    return 1\n    return 2\n}\n"
        assert _unreachable_lines(code) == [3]

    def test_pub_fn_strict_mode(self):
        code = "pub fn value() -> int {\n    return 1\n    return 2\n}\n"
        assert _unreachable_lines(code, strict=True) == [3]

    def test_pub_fn_extra_spaces(self):
        code = "pub   fn value() -> int {\n    return 1\n    return 2\n}\n"
        assert _unreachable_lines(code) == [3]

    def test_pub_fn_no_dead_return_is_clean(self):
        code = "pub fn value() -> int {\n    return 1\n}\n"
        assert _unreachable_lines(code) == []

    def test_pub_fn_followed_by_another_fn(self):
        code = (
            "pub fn a() -> int {\n    return 1\n    return 2\n}\n"
            "fn b() -> int {\n    return 3\n    return 4\n}\n"
        )
        assert _unreachable_lines(code) == [3, 7]
