from lateralus_lang.repl_enhanced import REPLSession


def test_quoted_delimiters_do_not_change_continuation_depth():
    session = REPLSession(color=False)
    assert not session.needs_continuation('println("{")')
    assert not session.needs_continuation('print("(")')
    assert not session.needs_continuation(r'print("\"[")')
    assert session.needs_continuation('fn f() { print("}")')
    assert not session.needs_continuation('fn f() { print("}")\n}')
