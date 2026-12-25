import pytest

from lateralus_lang import Compiler, Target


def run(source):
    result = Compiler().compile_source(source, target=Target.PYTHON)
    assert result.ok
    exec(result.python_src, {})


def test_uncaught_string_throw_reports_the_value():
    with pytest.raises(Exception, match="^boom$") as raised:
        run('fn main() { throw "boom" }')
    assert type(raised.value).__name__ == "_LtlThrownValue"


def test_recover_receives_thrown_value(capsys):
    run('''
fn main() {
    try { throw 42 } recover * (err) { println(err + 1) }
}
''')
    assert capsys.readouterr().out == "43\n"
