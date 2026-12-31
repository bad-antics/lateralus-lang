import pytest

from lateralus_lang.lexer import Lexer, LexError, TK


@pytest.mark.parametrize("source", ['"unfinished', '"x\\', '"x\\"', '"{name}'])
def test_unclosed_string_points_to_opening_quote(source):
    with pytest.raises(LexError, match="Unterminated string") as error:
        Lexer("  " + source, "input.ltl").tokenize()
    assert (error.value.file, error.value.line, error.value.col) == ("input.ltl", 1, 3)


def test_closed_string_with_an_escaped_quote():
    token = Lexer('"x\\""').tokenize()[0]
    assert token.kind == TK.STRING
    assert token.value == 'x"'
