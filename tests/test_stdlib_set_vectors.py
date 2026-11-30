"""
Pinned test vectors for `stdlib.set` deterministic semantics.
Ensures sets remain sorted and deduplicated.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.compiler import Compiler, Target


def test_stdlib_set_deterministic_semantics():
    src = """
import stdlib.set

fn test_vectors() -> bool {
    let raw = [4, 1, 9, 1, 4, 2]
    let s = set.from_list(raw)
    // Should be sorted and deduplicated: [1, 2, 4, 9]
    return s == [1, 2, 4, 9]
}
"""
    result = Compiler().compile_source(src, target=Target.PYTHON)
    assert result.ok, result.error
    # Execute python snippet or verify AST / bytecode equivalence
    local_vars: dict = {}
    exec(result.python_src, {}, local_vars)
    assert "test_vectors" in local_vars
    assert local_vars["test_vectors"]() is True