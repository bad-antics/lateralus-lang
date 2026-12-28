"""
tests/test_compiler.py  -  End-to-end compiler pipeline tests
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest

from lateralus_lang.compiler import Compiler, CompileResult, Target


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


class TestGoldenSectionRuntime:
    @staticmethod
    def golden_section():
        r = check("let x = 1")
        start = r.python_src.index("def golden_section")
        end = r.python_src.index("\n# ──", start)
        namespace = {}
        exec(r.python_src[start:end], namespace)
        return namespace["golden_section"]

    def test_default_tolerance_finds_quadratic_minimum(self):
        golden = self.golden_section()
        f = lambda x: (x - 100000000.0) ** 2
        result = golden(f, 99999999.0, 100000001.0)
        assert abs(result - 100000000.0) < 1e-6

    def test_zero_tolerance_terminates(self):
        golden = self.golden_section()
        result = golden(lambda x: abs(x), -1.0, 1.0, 0)
        assert abs(result) < 1e-12

    def test_negative_tolerance_uses_no_forced_width(self):
        golden = self.golden_section()
        result = golden(lambda x: (x - 2.0) ** 2, 0.0, 4.0, -1.0)
        assert abs(result - 2.0) < 1e-12

    def test_wide_opposite_sign_bracket_does_not_overflow(self):
        golden = self.golden_section()
        result = golden(lambda x: abs(x), -1.0e308, 1.0e308)
        assert abs(result) < 1e298

    def test_equal_large_bounds_returns_the_bound(self):
        golden = self.golden_section()
        bound = 1.0e308
        assert golden(lambda x: x * x, bound, bound) == bound

    def test_reverse_bracket_is_normalized(self):
        golden = self.golden_section()
        result = golden(lambda x: (x - 3.0) ** 2, 5.0, 1.0)
        assert abs(result - 3.0) < 1e-8

    def test_ulp_scale_stalls_terminate(self):
        golden = self.golden_section()
        minimum = 100000000.0
        result = golden(lambda x: (x - minimum) ** 2, minimum - 0.001, minimum + 0.001)
        assert abs(result - minimum) < 1e-7

    def test_custom_tolerance_is_respected(self):
        golden = self.golden_section()
        tol = 1e-4
        result = golden(lambda x: (x - 0.25) ** 2, 0.0, 1.0, tol)
        assert abs(result - 0.25) <= tol

    def test_left_boundary_minimum(self):
        golden = self.golden_section()
        result = golden(lambda x: x, 2.0, 10.0)
        assert abs(result - 2.0) < 1e-8

    def test_right_boundary_minimum(self):
        golden = self.golden_section()
        result = golden(lambda x: -x, 2.0, 10.0)
        assert abs(result - 10.0) < 1e-8

    def test_none_tolerance_terminates(self):
        golden = self.golden_section()
        result = golden(lambda x: (x - 1.0) ** 2, 0.0, 2.0, None)
        assert abs(result - 1.0) < 1e-12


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
