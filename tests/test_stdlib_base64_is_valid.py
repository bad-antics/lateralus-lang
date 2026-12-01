import pathlib

from lateralus_lang.compiler import Compiler, Target

def compile_base64():
    path = pathlib.Path(__file__).parent.parent / "stdlib" / "base64.ltl"
    src = path.read_text()
    result = Compiler().compile_source(src, target=Target.PYTHON, filename="base64.ltl")
    assert result.ok, f"Compilation failed: {[e.message for e in result.errors]}"
    module = {}
    exec(result.python_src, module)
    return module

def test_is_valid_rejects_malformed_padding():
    mod = compile_base64()
    is_valid = mod["is_valid"]
    malformed = ["====", "=AAA", "AA=A", "AA==AAAA"]
    for s in malformed:
        assert not is_valid(s), f"is_valid should be False for {s!r}"
    # valid examples
    assert is_valid("")
    assert is_valid("TWFu")