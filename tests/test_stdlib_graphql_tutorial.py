"""Test for the stdlib.graphql tutorial rendering a parameterized query with a nested field."""
from __future__ import annotations

import pathlib
import sys

import pytest

from lateralus_lang.compiler import Compiler, Target

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
GRAPHQL_FILE = REPO_ROOT / "stdlib" / "graphql.ltl"


def _compile_and_load(path: pathlib.Path):
    """Compile the given .ltl file to Python and return a module dict."""
    result = Compiler().compile_source(
        path.read_text(encoding="utf-8"),
        target=Target.PYTHON,
        filename=path.name,
    )
    assert result.ok, f"Compilation failed: {result.err}"
    module_dict: dict = {}
    exec(result.python_src, module_dict)
    return module_dict


def test_render_query_matches_expected():
    """Ensure the tutorial query renders exactly as expected."""
    mod = _compile_and_load(GRAPHQL_FILE)
    assert "render_query" in mod, "render_query function not found in compiled module"
    rendered = mod["render_query"]()
    expected = """query GetUser($id: ID!) {
  user(id: $id) {
    name
    email
  }
}"""
    assert rendered == expected