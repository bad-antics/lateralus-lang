import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest

from lateralus_lang.compiler import Compiler, Target

def run_ltl(src):
    import contextlib, io
    py = Compiler().compile_source(src, target=Target.PYTHON, filename="<test>").python_src
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(py, {"__builtins__": __builtins__})
    return buf.getvalue()

def test_enc_bulk_string_utf8_length():
    src = '''
import "stdlib/resp"

fn main() {
    println(resp.enc_bulk_string("café"))
}
'''
    out = run_ltl(src)
    assert "$5\r\ncafé\r\n" in out

def test_decode_bulk_malformed_length():
    src = '''
import "stdlib/resp"

fn main() {
    println(resp.decode("$abc\r\n", 0))
}
'''
    out = run_ltl(src)
    # Should not crash and return nil with original cursor (0)
    assert "nil" in out

def test_decode_bulk_truncated():
    src = '''
import "stdlib/resp"

fn main() {
    println(resp.decode("$10\r\nhi", 0))
}
'''
    out = run_ltl(src)
    # Should return nil and cursor 0 (no progress)
    assert "nil" in out

def test_decode_array_truncated():
    src = '''
import "stdlib/resp"

fn main() {
    println(resp.decode("*2\r\n+OK\r\n", 0))
}
'''
    out = run_ltl(src)
    # Incomplete array should yield nil without advancing cursor
    assert "nil" in out

def test_type_of_simple_non_string():
    src = '''
import "stdlib/resp"

fn main() {
    println(resp.type_of_simple(123))
}
'''
    out = run_ltl(src)
    assert "int" in out