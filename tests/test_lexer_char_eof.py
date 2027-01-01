import pytest

from lateralus_lang.lexer import LexError, lex


@pytest.mark.parametrize("tail", ["'", "'\\"])
def test_char_literal_eof_raises_lexerror(tail):
    with pytest.raises(LexError, match="Unterminated char literal"):
        lex("\n  " + tail, "demo.ltl")


def test_incomplete_char_literal_reports_opening_quote():
    with pytest.raises(LexError, match="demo.ltl:2:3"):
        lex("\n  'a", "demo.ltl")
