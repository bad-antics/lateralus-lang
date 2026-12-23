from lateralus_lang.codegen.python import transpile_to_python
from lateralus_lang.parser import parse

def test_comment_only_branches_are_valid_python(capsys):
    source = """
fn check(flag) {
    if flag {
        // Nothing to do.
    } else {
        // Nothing to do.
    }
    println(42)
}
check(true)
check(false)
"""
    exec(transpile_to_python(parse(source)), {})
    assert capsys.readouterr().out.splitlines() == ["42", "42"]
