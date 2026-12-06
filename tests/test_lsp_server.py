"""
Tests for the LATERALUS LSP server.
"""
from pathlib import Path

from lateralus_lang.lsp_server import (
    DocumentManager,
    LateralusLSP,
    StdlibIndex,
    TextDocument,
    build_stdlib_index,
    collect_diagnostics,
    find_stdlib_dir,
    get_completions,
    get_definition,
    get_document_symbols,
    get_hover,
    get_references,
    get_signature_help,
    parse_stdlib_file,
    parse_stdlib_source,
)


class TestTextDocument:
    def test_create(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "let x = 42\nprintln(x)")
        assert len(doc.lines) == 2
        assert doc.get_line(0) == "let x = 42"
        assert doc.get_line(1) == "println(x)"

    def test_get_word_at(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "let x = 42")
        assert doc.get_word_at(0, 0) == "let"
        assert doc.get_word_at(0, 4) == "x"

    def test_update(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "let x = 1")
        doc.update("let x = 2\nlet y = 3", 2)
        assert doc.version == 2
        assert len(doc.lines) == 2

    def test_get_line_out_of_range(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "hello")
        assert doc.get_line(999) == ""

    def test_get_word_at_edge(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "")
        assert doc.get_word_at(0, 0) == ""


class TestDocumentManager:
    def test_open_and_get(self):
        dm = DocumentManager()
        dm.open("file:///a.ltl", "lateralus", 1, "hello")
        doc = dm.get("file:///a.ltl")
        assert doc is not None
        assert doc.text == "hello"

    def test_close(self):
        dm = DocumentManager()
        dm.open("file:///a.ltl", "lateralus", 1, "hello")
        dm.close("file:///a.ltl")
        assert dm.get("file:///a.ltl") is None

    def test_update(self):
        dm = DocumentManager()
        dm.open("file:///a.ltl", "lateralus", 1, "old")
        dm.update("file:///a.ltl", "new", 2)
        doc = dm.get("file:///a.ltl")
        assert doc.text == "new"
        assert doc.version == 2


class TestDiagnostics:
    def test_var_warning(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "var x = 42")
        diagnostics = collect_diagnostics(doc)
        assert len(diagnostics) >= 1
        assert "let" in diagnostics[0]["message"]

    def test_semicolon_info(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "let x = 42;")
        diagnostics = collect_diagnostics(doc)
        semi_diags = [d for d in diagnostics if "Semicolon" in d["message"] or "emicolon" in d["message"]]
        assert len(semi_diags) >= 1

    def test_clean_code(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "let x = 42\nprintln(x)")
        diagnostics = collect_diagnostics(doc)
        # Should have no errors (warnings possible but no actual errors)
        errors = [d for d in diagnostics if d.get("severity") == 1]
        assert len(errors) == 0


class TestCompletions:
    def test_keyword_completion(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "f")
        items = get_completions(doc, 0, 1)
        labels = [i["label"] for i in items]
        assert "fn" in labels or any("fn" in l for l in labels)

    def test_builtin_completion(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "pri")
        items = get_completions(doc, 0, 3)
        labels = [i["label"] for i in items]
        assert "println" in labels

    def test_type_completion_after_colon(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "let x: i")
        items = get_completions(doc, 0, 8)
        labels = [i["label"] for i in items]
        assert "int" in labels

    def test_all_completions(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "")
        items = get_completions(doc, 0, 0)
        assert len(items) > 0


class TestHover:
    def test_keyword_hover(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "fn hello() {}")
        hover = get_hover(doc, 0, 0)
        assert hover is not None
        assert "function" in hover["contents"]["value"].lower()

    def test_builtin_hover(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "println(42)")
        hover = get_hover(doc, 0, 3)
        assert hover is not None
        assert "print" in hover["contents"]["value"].lower()

    def test_unknown_hover(self):
        doc = TextDocument("file:///test.ltl", "lateralus", 1, "xyz123")
        hover = get_hover(doc, 0, 3)
        assert hover is None


class TestLSPServer:
    def test_initialize(self):
        server = LateralusLSP()
        response = server.handle_message({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {},
        })
        assert response is not None
        assert response["result"]["capabilities"]["completionProvider"]
        assert response["result"]["serverInfo"]["name"] == "lateralus-lsp"

    def test_shutdown(self):
        server = LateralusLSP()
        response = server.handle_message({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "shutdown",
            "params": {},
        })
        assert response["result"] is None
        assert server.shutdown_requested

    def test_did_open(self):
        server = LateralusLSP()
        server.handle_message({
            "jsonrpc": "2.0",
            "method": "textDocument/didOpen",
            "params": {
                "textDocument": {
                    "uri": "file:///test.ltl",
                    "languageId": "lateralus",
                    "version": 1,
                    "text": "let x = 42",
                },
            },
        })
        doc = server.documents.get("file:///test.ltl")
        assert doc is not None

    def test_completion_request(self):
        server = LateralusLSP()
        # Open a document first
        server.handle_message({
            "jsonrpc": "2.0",
            "method": "textDocument/didOpen",
            "params": {
                "textDocument": {
                    "uri": "file:///test.ltl",
                    "languageId": "lateralus",
                    "version": 1,
                    "text": "fn",
                },
            },
        })
        # Request completions
        response = server.handle_message({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "textDocument/completion",
            "params": {
                "textDocument": {"uri": "file:///test.ltl"},
                "position": {"line": 0, "character": 2},
            },
        })
        assert response is not None
        assert "items" in response["result"]

    def test_hover_request(self):
        server = LateralusLSP()
        server.handle_message({
            "jsonrpc": "2.0",
            "method": "textDocument/didOpen",
            "params": {
                "textDocument": {
                    "uri": "file:///test.ltl",
                    "languageId": "lateralus",
                    "version": 1,
                    "text": "println(42)",
                },
            },
        })
        response = server.handle_message({
            "jsonrpc": "2.0",
            "id": 4,
            "method": "textDocument/hover",
            "params": {
                "textDocument": {"uri": "file:///test.ltl"},
                "position": {"line": 0, "character": 3},
            },
        })
        assert response is not None


# --- Document Symbols -------------------------------------------------

class TestDocumentSymbols:
    """Tests for textDocument/documentSymbol (outline / breadcrumbs)."""

    def _doc(self, source: str) -> TextDocument:
        return TextDocument("file:///test.ltl", "lateralus", 1, source)

    def test_function_symbol(self):
        syms = get_document_symbols(self._doc("fn greet(name: str) {\n    println(name)\n}"))
        names = [s["name"] for s in syms]
        assert "greet" in names
        assert syms[0]["kind"] == 12  # Function

    def test_struct_symbol(self):
        syms = get_document_symbols(self._doc("struct Point {\n    x: float\n    y: float\n}"))
        assert syms[0]["name"] == "Point"
        assert syms[0]["kind"] == 5  # Class (struct)

    def test_enum_symbol(self):
        syms = get_document_symbols(self._doc("enum Color {\n    Red,\n    Green,\n}"))
        assert syms[0]["name"] == "Color"
        assert syms[0]["kind"] == 10  # Enum

    def test_trait_symbol(self):
        syms = get_document_symbols(self._doc("trait Printable {\n    fn to_str(self) -> str\n}"))
        assert syms[0]["name"] == "Printable"
        assert syms[0]["kind"] == 11  # Interface

    def test_const_symbol(self):
        syms = get_document_symbols(self._doc("const PI = 3.14159"))
        assert syms[0]["name"] == "PI"
        assert syms[0]["kind"] == 14  # Constant

    def test_let_top_level(self):
        syms = get_document_symbols(self._doc("let counter = 0"))
        assert syms[0]["name"] == "counter"
        assert syms[0]["kind"] == 13  # Variable

    def test_impl_block(self):
        src = "impl Point {\n    fn distance(self) -> float {\n        return 0.0\n    }\n}"
        syms = get_document_symbols(self._doc(src))
        names = [s["name"] for s in syms]
        assert "impl Point" in names

    def test_pub_fn_symbol(self):
        syms = get_document_symbols(self._doc("pub fn hello() {\n}"))
        assert syms[0]["name"] == "hello"

    def test_async_fn_symbol(self):
        syms = get_document_symbols(self._doc("async fn fetch(url: str) {\n}"))
        assert syms[0]["name"] == "fetch"

    def test_pub_struct_symbol(self):
        syms = get_document_symbols(self._doc("pub struct Config {\n    debug: bool\n}"))
        assert syms[0]["name"] == "Config"

    def test_multiple_symbols(self):
        src = "fn a() {}\nfn b() {}\nstruct C {}\nenum D {}\nconst E = 1"
        syms = get_document_symbols(self._doc(src))
        names = [s["name"] for s in syms]
        assert names == ["a", "b", "C", "D", "E"]

    def test_import_symbol(self):
        syms = get_document_symbols(self._doc("import math"))
        assert syms[0]["name"] == "math"
        assert syms[0]["kind"] == 2  # Module

    def test_type_alias_symbol(self):
        syms = get_document_symbols(self._doc("type Callback = fn"))
        assert syms[0]["name"] == "Callback"

    def test_nested_let_not_shown(self):
        src = "fn foo() {\n    let x = 42\n}"
        syms = get_document_symbols(self._doc(src))
        names = [s["name"] for s in syms]
        assert "x" not in names

    def test_empty_document(self):
        syms = get_document_symbols(self._doc(""))
        assert syms == []


# --- Go-to-Definition -------------------------------------------------

class TestDefinition:
    """Tests for textDocument/definition."""

    def _doc(self, source: str) -> TextDocument:
        return TextDocument("file:///test.ltl", "lateralus", 1, source)

    def test_find_function(self):
        doc = self._doc("fn greet(name: str) {\n    println(name)\n}\ngreet(\"hi\")")
        defn = get_definition(doc, 3, 2)  # 'greet' on the call line
        assert defn is not None
        assert defn["range"]["start"]["line"] == 0

    def test_find_let_binding(self):
        doc = self._doc("let x = 42\nprintln(x)")
        defn = get_definition(doc, 1, 9)  # 'x' on the println line
        assert defn is not None
        assert defn["range"]["start"]["line"] == 0

    def test_find_struct(self):
        doc = self._doc("struct Point {\n    x: float\n}\nlet p = Point(1.0)")
        defn = get_definition(doc, 3, 10)  # 'Point' on let line
        assert defn is not None
        assert defn["range"]["start"]["line"] == 0

    def test_find_const(self):
        doc = self._doc("const PI = 3.14\nlet r = PI")
        defn = get_definition(doc, 1, 9)
        assert defn is not None
        assert defn["range"]["start"]["line"] == 0

    def test_no_definition_for_builtin(self):
        doc = self._doc("println(42)")
        defn = get_definition(doc, 0, 3)
        assert defn is None  # println is a builtin, not in document

    def test_self_reference_skipped(self):
        doc = self._doc("fn foo() {}")
        defn = get_definition(doc, 0, 4)  # 'foo' on its own decl line
        assert defn is None  # Should skip self-reference

    def test_enum_definition(self):
        doc = self._doc("enum Color {\n    Red,\n}\nlet c = Color()")
        defn = get_definition(doc, 3, 9)
        assert defn is not None
        assert defn["range"]["start"]["line"] == 0


# --- Find References --------------------------------------------------

class TestReferences:
    """Tests for textDocument/references."""

    def _doc(self, source: str) -> TextDocument:
        return TextDocument("file:///test.ltl", "lateralus", 1, source)

    def test_basic_references(self):
        doc = self._doc("let x = 42\nprintln(x)\nlet y = x + 1")
        refs = get_references(doc, 0, 4)  # 'x'
        assert len(refs) == 3  # decl + 2 uses

    def test_no_references(self):
        doc = self._doc("let x = 42")
        refs = get_references(doc, 0, 4, include_decl=False)
        assert len(refs) == 0  # Only decl, excluded

    def test_function_references(self):
        doc = self._doc("fn greet() {}\ngreet()\ngreet()")
        refs = get_references(doc, 0, 3)
        assert len(refs) == 3  # decl + 2 calls

    def test_word_boundary(self):
        doc = self._doc("let foo = 1\nlet foobar = 2\nprintln(foo)")
        refs = get_references(doc, 0, 4)  # 'foo'
        # Should NOT match 'foobar'
        assert len(refs) == 2


# --- Signature Help ---------------------------------------------------

class TestSignatureHelp:
    """Tests for textDocument/signatureHelp."""

    def _doc(self, source: str) -> TextDocument:
        return TextDocument("file:///test.ltl", "lateralus", 1, source)

    def test_builtin_signature(self):
        doc = self._doc("println(")
        sig = get_signature_help(doc, 0, 8)
        assert sig is not None
        assert len(sig["signatures"]) == 1
        assert sig["activeParameter"] == 0

    def test_user_function_signature(self):
        doc = self._doc("fn add(a: int, b: int) -> int {\n    return a + b\n}\nadd(1, 2)")
        sig = get_signature_help(doc, 3, 5)  # inside add(1,
        assert sig is not None
        assert "add" in sig["signatures"][0]["label"]

    def test_active_parameter_advances(self):
        doc = self._doc("fn add(a: int, b: int) -> int { return a + b }\nadd(1, ")
        sig = get_signature_help(doc, 1, 7)  # after comma
        assert sig is not None
        assert sig["activeParameter"] == 1

    def test_no_signature_outside_parens(self):
        doc = self._doc("let x = 42")
        sig = get_signature_help(doc, 0, 10)
        assert sig is None

    def test_nested_call(self):
        doc = self._doc("println(len(")
        sig = get_signature_help(doc, 0, 12)
        assert sig is not None
        assert "len" in sig["signatures"][0]["label"]


# --- LSP Server Protocol (new capabilities) ---------------------------

class TestLSPServerV2:
    """Tests for the new LSP v2 message handlers."""

    def _server_with_doc(self, source: str) -> LateralusLSP:
        server = LateralusLSP()
        server.handle_message({
            "jsonrpc": "2.0",
            "method": "textDocument/didOpen",
            "params": {
                "textDocument": {
                    "uri": "file:///test.ltl",
                    "languageId": "lateralus",
                    "version": 1,
                    "text": source,
                },
            },
        })
        return server

    def test_initialize_has_new_capabilities(self):
        server = LateralusLSP()
        resp = server.handle_message({
            "jsonrpc": "2.0", "id": 1,
            "method": "initialize", "params": {},
        })
        caps = resp["result"]["capabilities"]
        assert caps["documentSymbolProvider"] is True
        assert caps["definitionProvider"] is True
        assert caps["referencesProvider"] is True
        assert "triggerCharacters" in caps["signatureHelpProvider"]
        assert caps["documentFormattingProvider"] is True

    def test_document_symbol_request(self):
        server = self._server_with_doc("fn greet() {}\nstruct Point {}")
        resp = server.handle_message({
            "jsonrpc": "2.0", "id": 10,
            "method": "textDocument/documentSymbol",
            "params": {"textDocument": {"uri": "file:///test.ltl"}},
        })
        names = [s["name"] for s in resp["result"]]
        assert "greet" in names
        assert "Point" in names

    def test_definition_request(self):
        server = self._server_with_doc("fn greet() {}\ngreet()")
        resp = server.handle_message({
            "jsonrpc": "2.0", "id": 11,
            "method": "textDocument/definition",
            "params": {
                "textDocument": {"uri": "file:///test.ltl"},
                "position": {"line": 1, "character": 2},
            },
        })
        assert resp["result"] is not None
        assert resp["result"]["range"]["start"]["line"] == 0

    def test_references_request(self):
        server = self._server_with_doc("let x = 42\nprintln(x)")
        resp = server.handle_message({
            "jsonrpc": "2.0", "id": 12,
            "method": "textDocument/references",
            "params": {
                "textDocument": {"uri": "file:///test.ltl"},
                "position": {"line": 0, "character": 4},
                "context": {"includeDeclaration": True},
            },
        })
        assert len(resp["result"]) == 2

    def test_signature_help_request(self):
        server = self._server_with_doc("println(")
        resp = server.handle_message({
            "jsonrpc": "2.0", "id": 13,
            "method": "textDocument/signatureHelp",
            "params": {
                "textDocument": {"uri": "file:///test.ltl"},
                "position": {"line": 0, "character": 8},
            },
        })
        assert resp["result"] is not None
        assert len(resp["result"]["signatures"]) >= 1

    def test_formatting_request(self):
        server = self._server_with_doc("let x = 42   \n")  # trailing whitespace
        resp = server.handle_message({
            "jsonrpc": "2.0", "id": 14,
            "method": "textDocument/formatting",
            "params": {
                "textDocument": {"uri": "file:///test.ltl"},
                "options": {"tabSize": 4, "insertSpaces": True},
            },
        })
        # Should return at least one edit to clean trailing whitespace
        assert len(resp["result"]) >= 1

    def test_formatting_no_change(self):
        server = self._server_with_doc("let x = 42\n")
        resp = server.handle_message({
            "jsonrpc": "2.0", "id": 15,
            "method": "textDocument/formatting",
            "params": {
                "textDocument": {"uri": "file:///test.ltl"},
                "options": {"tabSize": 4},
            },
        })
        # Already formatted: should return empty edits
        assert resp["result"] == []


# --- Stdlib Signature Parser & Hover ----------------------------------


class TestStdlibSignatureParser:
    """Unit tests for parsing stdlib/*.ltl signatures and doc lines."""

    def test_real_stdlib_index_populated(self):
        stdlib_dir = find_stdlib_dir()
        assert stdlib_dir is not None and stdlib_dir.is_dir()

        index = build_stdlib_index(stdlib_dir)
        assert len(index) > 1000
        assert len(index.modules) > 100

        for fn in index.by_qualified.values():
            assert fn.signature.count("(") == fn.signature.count(")")
            assert "\n" not in fn.signature
            assert "\n" not in fn.doc

    def test_real_multiline_signature_and_first_doc_line(self):
        stdlib_dir = find_stdlib_dir()
        assert stdlib_dir is not None

        funcs = parse_stdlib_file(stdlib_dir / "chacha20.ltl", stdlib_dir)
        by_name = {f.name: f for f in funcs}

        # Public functions are indexed; private helpers are skipped
        assert "block" in by_name
        assert "xor" in by_name
        assert "quarter_round" not in by_name
        assert "u32" not in by_name

        xor_fn = by_name["xor"]
        assert xor_fn.module == "chacha20"
        assert xor_fn.signature == (
            "pub fn xor(key: list, nonce: list, initial_counter: int, data: list) -> list"
        )
        # Only the first docstring line of the 3-line /// comment is kept
        assert xor_fn.doc == "Encrypt or decrypt (same op, XOR is its own inverse)."

    def test_real_amqp_multiline_and_double_slash_doc(self):
        stdlib_dir = find_stdlib_dir()
        assert stdlib_dir is not None

        funcs = parse_stdlib_file(stdlib_dir / "amqp.ltl", stdlib_dir)
        by_name = {f.name: f for f in funcs}

        pub_frames = by_name["publish_frames"]
        assert pub_frames.signature == (
            "pub fn publish_frames(channel: int, exchange: str, routing_key: str, "
            "mandatory: bool, immediate: bool, body: list) -> list"
        )
        assert pub_frames.doc == "Build a full publish triple of frames for one body payload."

        short_str = by_name["enc_short_str"]
        assert short_str.signature == "pub fn enc_short_str(s: str) -> list"
        assert short_str.doc == "Short string: 1-byte length + bytes."

        # Single-line function body stops before '{'
        enc_u8 = by_name["enc_u8"]
        assert enc_u8.signature == "pub fn enc_u8(v: int) -> list"

    def test_real_generic_signatures(self):
        stdlib_dir = find_stdlib_dir()
        assert stdlib_dir is not None

        val_funcs = {
            f.name: f
            for f in parse_stdlib_file(stdlib_dir / "validation.ltl", stdlib_dir)
        }
        custom = val_funcs["customValidator"]
        assert custom.signature == (
            "fn customValidator<T>(self, validatorFn: fn(any) -> Result<Boolean, Error>) "
            "-> Validator"
        )

        tz_funcs = {
            f.name: f
            for f in parse_stdlib_file(stdlib_dir / "time" / "tz.ltl", stdlib_dir)
        }
        load_fn = tz_funcs["load"]
        assert load_fn.module == "time.tz"
        assert load_fn.signature == "pub fn load(name: String) -> Result<Tz, TzError>"
        assert load_fn.doc == 'Load a zone by IANA name, e.g. "America/Los_Angeles".'

    def test_real_default_args_and_dash_comments(self):
        stdlib_dir = find_stdlib_dir()
        assert stdlib_dir is not None

        json_funcs = {
            f.name: f
            for f in parse_stdlib_file(stdlib_dir / "json.ltl", stdlib_dir)
        }
        pretty = json_funcs["pretty"]
        assert pretty.signature == "fn pretty(value: any, indent: int = 2) -> str"
        assert pretty.doc == "Convert to pretty-printed JSON"

        net_funcs = {
            f.name: f
            for f in parse_stdlib_file(stdlib_dir / "network.ltl", stdlib_dir)
        }
        http_get = net_funcs["http_get"]
        assert http_get.signature == (
            "fn http_get(url: str, headers: dict = {}, timeout: float = 30.0) -> Response"
        )
        assert http_get.doc == "Perform an HTTP GET request"

    def test_real_block_comment_and_body_docstring(self):
        stdlib_dir = find_stdlib_dir()
        assert stdlib_dir is not None

        # bitpack.ltl uses /** ... */ block comments and ends with a truncated line
        bitpack_funcs = {
            f.name: f
            for f in parse_stdlib_file(stdlib_dir / "bitpack.ltl", stdlib_dir)
        }
        pack_i8 = bitpack_funcs["packInt8"]
        assert pack_i8.signature == "fn packInt8(value: Int8) -> [UInt8]"
        assert pack_i8.doc == "Packs an integer into a byte array."
        assert "unpackInt8" not in bitpack_funcs

        # compress.ltl uses body triple-quoted docstrings
        comp_funcs = {
            f.name: f
            for f in parse_stdlib_file(stdlib_dir / "compress.ltl", stdlib_dir)
        }
        comp = comp_funcs["compress"]
        assert comp.signature == "fn compress(data: list[str]) -> list[byte]"
        assert comp.doc == "Compresses input data using Run-Length Encoding (RLE)."

    def test_synthetic_generics_where_defaults_and_visibility(self):
        source = '''
// Section header separated by blank line (must not attach to fn)

/// Sort items using a key extractor.
/// Second line of doc comment should not be included.
@inline
pub fn sort_by<T, K: Comparable>(
    items: list<T>,
    key: fn(T) -> K,
    sep: str = "  ",
    opts: dict = {},
) -> list<T>
    where T: Clone
{
    fn inner_helper(x: int) -> int {
        return x
    }
    return items
}

fn private_helper(x: int) -> int {
    return x + 1
}
'''
        funcs = parse_stdlib_source(source, "sample")
        assert len(funcs) == 1
        fn = funcs[0]
        assert fn.name == "sort_by"
        assert fn.module == "sample"
        assert fn.signature == (
            'pub fn sort_by<T, K: Comparable>(items: list<T>, key: fn(T) -> K, '
            'sep: str = "  ", opts: dict = {}) -> list<T> where T: Clone'
        )
        assert fn.doc == "Sort items using a key extractor."

    def test_build_index_missing_directory(self, tmp_path: Path):
        index = build_stdlib_index(tmp_path / "does_not_exist")
        assert isinstance(index, StdlibIndex)
        assert len(index) == 0


class TestStdlibHover:
    """Unit tests for stdlib hover resolution."""

    def test_plain_stdlib_function_hover(self):
        doc = TextDocument("file:///t.ltl", "lateralus", 1, "let h = hash64(buf, 0)")
        hover = get_hover(doc, 0, 10)
        assert hover is not None
        val = hover["contents"]["value"]
        assert "```lateralus\npub fn hash64(buf: list, seed: int) -> int\n```" in val
        assert "Hash a raw byte list with optional 64-bit seed." in val
        assert "stdlib.xxhash" in val

    def test_module_qualified_hover_forms(self):
        src = "\n".join([
            "let c = chacha20.xor(key, nonce, 1, data)",
            "let g = stdlib.math.gcd(48, 18)",
            "let h = xxhash::hash64(data, 0)",
            'let z = time.tz.load("UTC")',
            'let m = regex.match("[a-z]+", "abc")',
            "let s = math.sqrt(9.0)",
        ])
        doc = TextDocument("file:///t.ltl", "lateralus", 1, src)

        h_xor = get_hover(doc, 0, 18)
        assert h_xor is not None
        assert "pub fn xor(key: list, nonce: list, initial_counter: int, data: list) -> list" in (
            h_xor["contents"]["value"]
        )
        assert "Encrypt or decrypt (same op, XOR is its own inverse)." in h_xor["contents"]["value"]

        h_gcd = get_hover(doc, 1, 21)
        assert h_gcd is not None
        assert "pub fn gcd(a: int, b: int) -> int" in h_gcd["contents"]["value"]

        h_hash = get_hover(doc, 2, 18)
        assert h_hash is not None
        assert "pub fn hash64(buf: list, seed: int) -> int" in h_hash["contents"]["value"]

        h_tz = get_hover(doc, 3, 17)
        assert h_tz is not None
        assert "pub fn load(name: String) -> Result<Tz, TzError>" in h_tz["contents"]["value"]
        assert 'Load a zone by IANA name, e.g. "America/Los_Angeles".' in h_tz["contents"]["value"]

        # Qualified keyword collision resolves to stdlib.regex.match
        h_match = get_hover(doc, 4, 15)
        assert h_match is not None
        assert "pub fn match(pattern: str, text: str) -> map" in h_match["contents"]["value"]

        # Qualified builtin collision resolves to stdlib.math.sqrt
        h_sqrt = get_hover(doc, 5, 14)
        assert h_sqrt is not None
        assert "pub fn sqrt(x: float) -> float" in h_sqrt["contents"]["value"]

    def test_import_alias_and_disambiguation(self):
        src = "\n".join([
            "import stdlib.xxhash as xh",
            "import json",
            "from stdlib.math import gcd as gcf",
            "let h = xh.hash64(data, 0)",
            'let v = parse("{}")',
            "let g = gcf(12, 8)",
        ])
        doc = TextDocument("file:///t.ltl", "lateralus", 1, src)

        h_alias = get_hover(doc, 3, 12)
        assert h_alias is not None
        assert "pub fn hash64(buf: list, seed: int) -> int" in h_alias["contents"]["value"]

        # 'parse' exists in several modules; 'import json' disambiguates it to stdlib.json
        h_parse = get_hover(doc, 4, 10)
        assert h_parse is not None
        assert "fn parse(text: str) -> any" in h_parse["contents"]["value"]
        assert "Parse a JSON string into a LATERALUS value" in h_parse["contents"]["value"]
        assert "stdlib.json" in h_parse["contents"]["value"]

        h_gcf = get_hover(doc, 5, 9)
        assert h_gcf is not None
        assert "pub fn gcd(a: int, b: int) -> int" in h_gcf["contents"]["value"]

    def test_flattened_prefixed_stdlib_call(self):
        doc = TextDocument(
            "file:///t.ltl",
            "lateralus",
            1,
            'let ac = aho_corasick_build(["he", "she"])',
        )
        hover = get_hover(doc, 0, 15)
        assert hover is not None
        assert "pub fn build(patterns: list) -> dict" in hover["contents"]["value"]
        assert "stdlib.aho_corasick" in hover["contents"]["value"]

    def test_non_stdlib_symbols_unchanged(self):
        src = "\n".join([
            "println(42)",
            "match x { _ => 0 }",
            "let u = my_obj.parse()",
            "let z = xyz123",
        ])
        doc = TextDocument("file:///t.ltl", "lateralus", 1, src)

        h_builtin = get_hover(doc, 0, 2)
        assert h_builtin is not None
        assert "fn println(value: any)" in h_builtin["contents"]["value"]
        assert "Print a value followed by newline" in h_builtin["contents"]["value"]

        h_kw = get_hover(doc, 1, 2)
        assert h_kw is not None
        assert "Pattern matching" in h_kw["contents"]["value"]

        # Non-stdlib qualifier must not produce false-positive stdlib hover
        assert get_hover(doc, 2, 16) is None
        assert get_hover(doc, 3, 10) is None


class TestStdlibHoverEndToEnd:
    """End-to-end LSP hover checks against a live LateralusLSP instance."""

    def test_lsp_end_to_end_stdlib_hover(self):
        server = LateralusLSP()
        assert len(server.stdlib_index) > 1000

        init_resp = server.handle_message({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {},
        })
        assert init_resp is not None
        assert init_resp["result"]["capabilities"]["hoverProvider"] is True

        sample_doc = "\n".join([
            "import stdlib.chacha20",
            "import stdlib.xxhash",
            "from stdlib.json import pretty",
            "",
            "fn run(key: list, nonce: list, data: list) {",
            "    let ct = chacha20.xor(key, nonce, 1, data)",
            "    let digest = hash64(ct, 0)",
            "    let out = pretty(digest, 2)",
            "    println(out)",
            "    let unknown_var = not_a_stdlib_fn(1)",
            "}",
        ])
        server.handle_message({
            "jsonrpc": "2.0",
            "method": "textDocument/didOpen",
            "params": {
                "textDocument": {
                    "uri": "file:///sample.ltl",
                    "languageId": "lateralus",
                    "version": 1,
                    "text": sample_doc,
                },
            },
        })

        def hover_at(req_id: int, line: int, col: int):
            return server.handle_message({
                "jsonrpc": "2.0",
                "id": req_id,
                "method": "textDocument/hover",
                "params": {
                    "textDocument": {"uri": "file:///sample.ltl"},
                    "position": {"line": line, "character": col},
                },
            })

        # 1. Qualified multi-line stdlib function with multi-line /// doc
        r_xor = hover_at(2, 5, 23)
        assert r_xor is not None and r_xor["result"] is not None
        xor_md = r_xor["result"]["contents"]["value"]
        assert r_xor["result"]["contents"]["kind"] == "markdown"
        assert "```lateralus\npub fn xor(key: list, nonce: list, initial_counter: int, data: list) -> list\n```" in xor_md
        assert "Encrypt or decrypt (same op, XOR is its own inverse)." in xor_md

        # 2. Plain stdlib function name with /// doc
        r_hash = hover_at(3, 6, 18)
        assert r_hash is not None and r_hash["result"] is not None
        hash_md = r_hash["result"]["contents"]["value"]
        assert "```lateralus\npub fn hash64(buf: list, seed: int) -> int\n```" in hash_md
        assert "Hash a raw byte list with optional 64-bit seed." in hash_md

        # 3. Imported legacy stdlib function with default arg and -- doc
        r_pretty = hover_at(4, 7, 16)
        assert r_pretty is not None and r_pretty["result"] is not None
        pretty_md = r_pretty["result"]["contents"]["value"]
        assert "```lateralus\nfn pretty(value: any, indent: int = 2) -> str\n```" in pretty_md
        assert "Convert to pretty-printed JSON" in pretty_md

        # 4. Builtin still works unchanged
        r_println = hover_at(5, 8, 6)
        assert r_println is not None and r_println["result"] is not None
        assert "fn println(value: any)" in r_println["result"]["contents"]["value"]

        # 5. Unknown identifier still returns None
        r_unknown = hover_at(6, 9, 25)
        assert r_unknown is not None and r_unknown["result"] is None

    def test_lsp_startup_parses_custom_stdlib_dir(self, tmp_path: Path):
        (tmp_path / "demo.ltl").write_text(
            "/// Compute greeting message.\n"
            "/// Extra details omitted from hover.\n"
            "pub fn greet<T>(\n"
            '    target: T,\n'
            '    prefix: str = "hello",\n'
            ") -> str {\n"
            "    return prefix\n"
            "}\n",
            encoding="utf-8",
        )
        server = LateralusLSP(stdlib_dir=tmp_path)
        server.handle_message({
            "jsonrpc": "2.0",
            "method": "textDocument/didOpen",
            "params": {
                "textDocument": {
                    "uri": "file:///custom.ltl",
                    "languageId": "lateralus",
                    "version": 1,
                    "text": 'demo.greet("world")',
                },
            },
        })
        resp = server.handle_message({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "textDocument/hover",
            "params": {
                "textDocument": {"uri": "file:///custom.ltl"},
                "position": {"line": 0, "character": 6},
            },
        })
        assert resp is not None and resp["result"] is not None
        md = resp["result"]["contents"]["value"]
        assert 'pub fn greet<T>(target: T, prefix: str = "hello") -> str' in md
        assert "Compute greeting message." in md
        assert "Extra details" not in md
