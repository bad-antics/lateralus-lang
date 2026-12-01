"""
Unit tests for stdlib.parquet footer parsing, pinned test vector,
and malformed-trailer negative cases.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest
from lateralus_lang.compiler import Compiler, Target
from lateralus_lang.vm.vm import VM


@pytest.fixture
def parquet_module_src():
    return (pathlib.Path(__file__).parent.parent / "stdlib" / "parquet.ltl").read_text()


def test_parquet_pinned_fixture(parquet_module_src):
    src = parquet_module_src + """
fn test_main() -> bool {
    let total_size = 1851;
    let mut fixture = bytes.allocate(total_size);
    fixture.write_le_uint32(total_size - 8, 730);
    fixture.write_string(total_size - 4, "PAR1");

    let footer = read_footer_bounds(fixture);
    return footer.metadata_offset == 1113 &&
           footer.metadata_length == 730 &&
           footer.magic == "PAR1";
}
"""
    comp = Compiler()
    res = comp.compile_source(src, target=Target.PYTHON)
    assert res.ok
    # Run generated code snippet
    namespace = {}
    exec(res.python_src, namespace)
    assert namespace["test_main"]() is True


def test_parquet_malformed_trailer_invalid_magic(parquet_module_src):
    src = parquet_module_src + """
fn test_bad_magic() -> string {
    let total_size = 100;
    let mut fixture = bytes.allocate(total_size);
    fixture.write_le_uint32(total_size - 8, 10);
    fixture.write_string(total_size - 4, "PARX"); // Invalid magic
    let footer = read_footer_bounds(fixture);
    return footer.magic;
}
"""
    comp = Compiler()
    res = comp.compile_source(src, target=Target.PYTHON)
    assert res.ok
    namespace = {}
    with pytest.raises(Exception, match="Invalid Parquet magic bytes"):
        exec(res.python_src, namespace)
        namespace["test_bad_magic"]()


def test_parquet_malformed_trailer_too_small(parquet_module_src):
    src = parquet_module_src + """
fn test_too_small() -> any {
    let mut fixture = bytes.allocate(5);
    return read_footer_bounds(fixture);
}
"""
    comp = Compiler()
    res = comp.compile_source(src, target=Target.PYTHON)
    assert res.ok
    namespace = {}
    with pytest.raises(Exception, match="Parquet file too small"):
        exec(res.python_src, namespace)
        namespace["test_too_small"]()