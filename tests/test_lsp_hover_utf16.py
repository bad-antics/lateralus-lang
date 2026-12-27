from runpy import run_path


LateralusLSP = run_path("lateralus_lang/lsp_server.py", run_name="lsp_hover_test")["LateralusLSP"]


def _hover(server, source, column):
    uri = "file:///hover.ltl"
    server.documents.open(uri, "lateralus", 1, source)
    return server.handle_message({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "textDocument/hover",
        "params": {
            "textDocument": {"uri": uri},
            "position": {"line": 0, "character": column},
        },
    })["result"]


def test_hover_uses_utf16_column_after_non_bmp_text():
    server = LateralusLSP()
    source = 'print("😀😀", len("x"))'
    index = source.index("len") + 2
    utf16_column = len(source[:index].encode("utf-16-le")) // 2

    result = _hover(server, source, utf16_column)

    assert result is not None
    assert "len" in result["contents"]["value"]


def test_hover_keeps_bmp_columns_unchanged():
    server = LateralusLSP()
    source = 'print("éé", len("x"))'
    index = source.index("len") + 2

    result = _hover(server, source, index)

    assert result is not None
    assert "len" in result["contents"]["value"]
