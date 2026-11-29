def test_variable_definition():
    lsp = LSPServer("test.ltl")
    assert lsp.get_definition(Position(0, 4))["range"] == {"start": {"line": 0, "character": 4}, "end": {"line": 0, "character": 5}}
    
def test_same_line_function_definition():
    lsp = LSPServer("test.ltl")
    assert lsp.get_definition(Position(2, 7))["range"] == {"start": {"line": 2, "character": 3}, "end": {"line": 2, "character": 8}}