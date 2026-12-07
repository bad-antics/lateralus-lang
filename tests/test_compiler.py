"""
tests/test_compiler.py  -  End-to-end compiler pipeline tests
"""
import os
import pathlib
import subprocess
import sys
import time
from types import SimpleNamespace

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


# --- Error reporting ----------------------------------------------------------

class TestStdlibTime:
    @pytest.mark.parametrize("alias", ["clock", "stdlib_time"])
    def test_stdlib_time_clock_contract(self, alias):
        import_stmt = "import stdlib.time"
        if alias == "clock":
            import_stmt += " as clock"
        r = check(import_stmt + f"""
import time as host_time
fn sample() {{
    let start = {alias}.perf_counter()
    {alias}.sleep(0.0)
    {alias}.sleep(0.01)
    return [{alias}.now(), {alias}.elapsed_ms(start), {alias}.elapsed_ms(10.125)]
}}
""")
        assert r.ok, r.summary()
        namespace = {}
        exec(r.python_src, namespace)
        readings = iter([10.0, 10.125, 10.125])
        sleeps = []
        namespace["_time"] = SimpleNamespace(
            time=lambda: 1700000000.0,
            perf_counter=lambda: next(readings),
            sleep=sleeps.append,
        )
        assert namespace["sample"]() == [1700000000.0, 125.0, 0.0]
        assert sleeps == [0.0, 0.01]
        assert namespace["host_time"] is time
        assert not hasattr(time, "now")

    @pytest.mark.skipif(not hasattr(time, "tzset"), reason="requires POSIX timezone control")
    @pytest.mark.parametrize("zone,iso,date", [
        ("UTC", "2023-11-14T22:13:20", "2023-11-14"),
        ("EST5", "2023-11-14T17:13:20", "2023-11-14"),
    ])
    def test_stdlib_time_local_formatting(self, monkeypatch, zone, iso, date):
        r = check("""
import stdlib.time as clock
fn formatted(ts: float) {
    return [clock.format_iso(ts), clock.format_date(ts)]
}
""")
        assert r.ok, r.summary()
        namespace = {}
        exec(r.python_src, namespace)
        try:
            with monkeypatch.context() as patch:
                patch.setenv("TZ", zone)
                time.tzset()
                assert namespace["formatted"](1700000000.0) == [iso, date]
                assert namespace["formatted"](1700000000.75) == [iso, date]
                assert namespace["formatted"](0.0) == [
                    time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(0.0)),
                    time.strftime("%Y-%m-%d", time.localtime(0.0)),
                ]
        finally:
            time.tzset()

    @pytest.mark.parametrize("command,path,expected", [
        ("run", "examples/time_tutorial.ltl", "Checksum: 499500"),
        ("test", "tests/stdlib_time_tutorial.ltl", "5 passed  0 failed"),
    ])
    def test_stdlib_time_tutorial_cli(self, command, path, expected):
        root = pathlib.Path(__file__).resolve().parent.parent
        result = subprocess.run(
            [sys.executable, "-m", "lateralus_lang", command, path],
            cwd=root,
            env={**os.environ, "TZ": "UTC", "TMPDIR": str(root / ".pytest_cache"),
                 "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert expected in result.stdout, result.stdout + result.stderr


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
