import pytest
from lateralus_lang.compiler import generate_bytecode, parse
from lateralus_lang.codegen.bytecode import BytecodeGenError
from lateralus_lang.vm.assembler import Bytecode

def test_generate_bytecode_accepts_parsed_source():
    assert isinstance(generate_bytecode(parse("fn main() { return 1 + 2 }")), Bytecode)

def test_generate_bytecode_reports_invalid_input():
    with pytest.raises(BytecodeGenError, match="Expected"):
        generate_bytecode(None)
