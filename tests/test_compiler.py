"""
tests/test_compiler.py  -  End-to-end compiler pipeline tests
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest

from lateralus_lang.codegen.python import transpile_to_python
from lateralus_lang.compiler import Compiler, CompileResult, Target
from lateralus_lang.parser import parse


@pytest.fixture
def compiler():
    return Compiler()


def check(src: str, target=Target.PYTHON) -> CompileResult:
    return Compiler().compile_source(src, target=target, filename="<test>")


# --- Compilation success guard -------------------------------------------------

class TestBasicCompilation:
    def test_empty_source(self):
        r = check("")
        assert r.ok

    def test_hello_world_python(self):
        r = check('fn main() { io.println("hello") }')
        assert r.ok
        assert r.python_src is not None

    def test_let_decl_check(self):
        r = check("let x = 10", target=Target.CHECK)
        assert r.ok

    def test_function_decl(self):
        r = check("fn add(a: int, b: int) -> int { return a + b }")
        assert r.ok


# --- Python transpiler output --------------------------------------------------

class TestPythonTranspiler:
    def test_let_becomes_assignment(self):
        r = check("let x = 42")
        assert r.ok
        assert "x = 42" in r.python_src

    def test_fn_becomes_def(self):
        r = check("fn greet(name: str) { }")
        assert r.ok
        assert "def greet" in r.python_src

    def test_return_statement(self):
        r = check("fn id(x: int) -> int { return x }")
        assert r.ok
        assert "return" in r.python_src

    def test_if_else(self):
        r = check("if x > 0 { } else { }")
        assert r.ok
        assert "if" in r.python_src
        assert "else" in r.python_src

    @pytest.mark.parametrize("use_match_stmt", [True, False])
    def test_match_named_constant(self, use_match_stmt):
        program = parse("""
            pub const EASY: int = 1
            fn pick(next_value, enabled: bool) -> int {
                match next_value() {
                    EASY if enabled => { return 11 }
                    EASY => { return 12 }
                    _ => { return 22 }
                }
            }
        """)
        namespace = {}
        exec(transpile_to_python(program, use_match_stmt=use_match_stmt), namespace)
        pick = namespace["pick"]
        # A one-item iterator also checks that the subject is evaluated only once.
        assert pick(iter([1]).__next__, True) == 11
        assert pick(iter([1]).__next__, False) == 12
        assert pick(iter([2]).__next__, True) == 22

    def test_match_lexical_constants_and_captures(self):
        result = check("""
            fn local(n: int) -> int {
                const item = 2
                match n { item => { return 11 } _ => { return 22 } }
            }
            fn capture(n: int) -> int {
                match n { item if item > 0 => { return item } _ => { return 0 } }
            }
            fn shadow(n: int, code: int) -> int {
                match n { code => { return code } }
            }
            fn guarded(n: int, _ltl_match_ｓｕｂｊｅｃｔ: int) -> int {
                match n { code => { return _ltl_match_ｓｕｂｊｅｃｔ } _ => { return 0 } }
            }
            fn sibling(n: int) -> int {
                match n { code if true => { return 10 } _ => { let code = 7 return code } }
            }
            const code = 1
        """)
        assert result.ok
        namespace = {}
        exec(result.python_src, namespace)
        assert namespace["local"](2) == 11
        assert namespace["local"](3) == 22
        assert namespace["capture"](5) == 5
        assert namespace["capture"](-1) == 0
        assert namespace["shadow"](5, 99) == 5
        assert namespace["guarded"](1, 99) == 99
        assert namespace["sibling"](1) == 10
        assert namespace["sibling"](5) == 7

    def test_while_loop(self):
        r = check("while i < 10 { i += 1 }")
        assert r.ok
        assert "while" in r.python_src

    def test_for_loop(self):
        r = check("for item in items { }")
        assert r.ok
        assert "for" in r.python_src
        assert "in" in r.python_src

    def test_pipeline_operator(self):
        r = check("let y = x |> double")
        assert r.ok
        # pipeline should expand to a call
        assert "double" in r.python_src

    def test_try_recover_becomes_try_except(self):
        r = check("try { } recover IOError(e) { }")
        assert r.ok
        assert "try" in r.python_src
        assert "except" in r.python_src

    def test_string_literal(self):
        r = check('let s = "hello world"')
        assert r.ok
        assert '"hello world"' in r.python_src or "'hello world'" in r.python_src

    def test_bool_literal(self):
        r = check("let flag = true")
        assert r.ok
        assert "True" in r.python_src

    def test_nil_becomes_none(self):
        r = check("let n = nil")
        assert r.ok
        assert "None" in r.python_src


# --- Error reporting ----------------------------------------------------------

class TestErrorReporting:
    def test_syntax_error_not_ok(self):
        r = check("fn { bad syntax !!!")
        assert not r.ok
        assert len(r.errors) > 0

    def test_errors_have_messages(self):
        r = check("@@@@")
        assert not r.ok
        for err in r.errors:
            assert err.message

    def test_compile_result_summary_on_success(self):
        r = check("let x = 1")
        s = r.summary()
        assert "OK" in s or "ok" in s.lower()

    def test_compile_result_summary_on_error(self):
        r = check("$$$invalid$$$")
        s = r.summary()
        assert "error" in s.lower() or "fail" in s.lower()


# --- Target: CHECK (lex + parse + semantic only) -------------------------------

class TestCheckTarget:
    def test_valid_code_ok(self):
        r = check("fn add(a: int, b: int) -> int { return a + b }", Target.CHECK)
        assert r.ok
        assert r.python_src is None
        assert r.bytecode  is None

    def test_invalid_code_not_ok(self):
        r = check("let = ", Target.CHECK)
        assert not r.ok


# --- Assembly target ----------------------------------------------------------

class TestAssemblyTarget:
    def test_assemble_simple(self):
        asm = ".section code\n_start:\n  PUSH_IMM 1\n  HALT\n"
        r = Compiler().compile_source(asm, target=Target.ASSEMBLE, filename="t.ltasm")
        assert r.ok
        assert r.bytecode is not None

    def test_assemble_bad_opcode(self):
        asm = ".section code\n_start:\n  FAKEOPCODE\n  HALT\n"
        r = Compiler().compile_source(asm, target=Target.ASSEMBLE, filename="t.ltasm")
        assert not r.ok


# --- CompileResult helpers ----------------------------------------------------

class TestCompileResult:
    def test_result_ok_flag(self):
        r = CompileResult(ok=True)
        assert r.ok

    def test_result_elapsed_non_negative(self):
        r = check("let x = 0")
        assert r.elapsed_ms >= 0

    def test_result_error_list_empty_on_success(self):
        r = check("fn f() { }")
        assert r.errors == [] or all(e.severity.value == "warning" for e in r.errors)
