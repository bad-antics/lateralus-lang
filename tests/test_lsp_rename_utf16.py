"""Regression coverage for the UTF-16 ranges returned by textDocument/rename."""

import pytest

from lateralus_lang.compiler import Compiler, Target
from lateralus_lang.lsp_server import LateralusLSP


def _rename_edits(source):
    server = LateralusLSP()
    uri = "test://rename-utf16.ltl"
    server.documents.open(uri, "lateralus", 1, source)
    response = server.handle_rename(1, {
        "textDocument": {"uri": uri},
        # An ASCII declaration isolates outgoing edit ranges from cursor decoding.
        "position": {"line": 0, "character": 5},
        "newName": "total",
    })
    return response["result"]["changes"][uri]


def _apply_utf16_edits(source, edits):
    """Apply edits using the code-unit offsets consumed by an LSP client."""
    lines = source.splitlines(keepends=True)
    for edit in sorted(edits, key=lambda item: (
        item["range"]["start"]["line"], item["range"]["start"]["character"]
    ), reverse=True):
        start, end = edit["range"]["start"], edit["range"]["end"]
        assert start["line"] == end["line"]
        line = lines[start["line"]].encode("utf-16-le")
        first, last = start["character"] * 2, end["character"] * 2
        assert 0 <= first <= last <= len(line)
        # Besides checking offsets, verify that each range selects the whole symbol.
        assert line[first:last].decode("utf-16-le") == "count"
        replacement = edit["newText"].encode("utf-16-le")
        lines[start["line"]] = (line[:first] + replacement + line[last:]).decode("utf-16-le")
    return "".join(lines)


@pytest.mark.parametrize("marker, reference_column", [
    ("A", 18),
    ("\u00e9", 18),
    ("\U0001f600", 19),
    ("\U0001f600\U0001f600", 21),
], ids=["ascii", "bmp", "emoji", "two-emoji"])
def test_rename_returns_utf16_ranges(marker, reference_column):
    source = f'let count = 1\nprintln("{marker}" + str(count))'
    edits = _rename_edits(source)
    assert [edit["range"] for edit in edits] == [
        {"start": {"line": 0, "character": 4}, "end": {"line": 0, "character": 9}},
        {"start": {"line": 1, "character": reference_column},
         "end": {"line": 1, "character": reference_column + 5}},
    ]
    renamed = _apply_utf16_edits(source, edits)
    assert renamed == source.replace("count", "total")
    result = Compiler().compile_source(renamed, target=Target.PYTHON)
    assert result.ok, result.errors


def test_rename_resets_utf16_columns_per_line_and_handles_repeated_uses():
    source = ('let count = 1\n'
              'println("\U0001f600" + str(count) + str(count))\n'
              'println("\u00e9" + str(count))\n'
              'println("\U0001f600\U0001f600" + str(count))')
    edits = _rename_edits(source)
    assert len(edits) == 5
    renamed = _apply_utf16_edits(source, edits)
    assert renamed == source.replace("count", "total")
    result = Compiler().compile_source(renamed, target=Target.PYTHON)
    assert result.ok, result.errors
