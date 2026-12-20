"""
Regression test for issue #2349: trapz overflow with large constant functions.

The generated Python trapz helper should not overflow when integrating
a constant function with large values over many panels.
"""
import pytest
from lateralus_lang.codegen.python import transpile_to_python
from lateralus_lang.parser import Parser
from lateralus_lang.lexer import Lexer


def test_trapz_large_constant_no_overflow():
    """Test that trapz doesn't overflow with large constant functions."""
    code = '''
fn constant(x: float) -> float {
    return 1.0e306
}
fn main() {
    println(trapz(constant, 0.0, 1.0, 1))
    println(trapz(constant, 0.0, 1.0, 1000))
}
'''
    
    lexer = Lexer(code)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    ast = parser.parse()
    python_code = transpile_to_python(ast)
    
    # Execute the generated Python code
    exec_globals = {}
    exec(python_code, exec_globals)
    
    # Capture output
    import io
    import sys
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()
    
    try:
        exec_globals['main']()
        output = sys.stdout.getvalue()
    finally:
        sys.stdout = old_stdout
    
    lines = output.strip().split('\n')
    
    # Both should be approximately 1e306, not infinity
    result1 = float(lines[0])
    result2 = float(lines[1])
    
    # Check that neither is infinity
    assert not (result1 == float('inf')), f"First result overflowed to infinity: {result1}"
    assert not (result2 == float('inf')), f"Second result overflowed to infinity: {result2}"
    
    # Check that both are approximately 1e306 (within 1% tolerance)
    expected = 1e306
    assert abs(result1 - expected) / expected < 0.01, f"First result {result1} not close to {expected}"
    assert abs(result2 - expected) / expected < 0.01, f"Second result {result2} not close to {expected}"


def test_trapz_basic_integration():
    """Test that trapz still computes basic integrals correctly."""
    code = '''
fn linear(x: float) -> float {
    return x
}
fn main() {
    println(trapz(linear, 0.0, 1.0, 100))
}
'''
    
    lexer = Lexer(code)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    ast = parser.parse()
    python_code = transpile_to_python(ast)
    
    # Execute the generated Python code
    exec_globals = {}
    exec(python_code, exec_globals)
    
    # Capture output
    import io
    import sys
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()
    
    try:
        exec_globals['main']()
        output = sys.stdout.getvalue()
    finally:
        sys.stdout = old_stdout
    
    result = float(output.strip())
    
    # Integral of x from 0 to 1 is 0.5
    expected = 0.5
    assert abs(result - expected) < 0.01, f"Result {result} not close to {expected}"


if __name__ == '__main__':
    test_trapz_large_constant_no_overflow()
    test_trapz_basic_integration()
    print("All tests passed!")
