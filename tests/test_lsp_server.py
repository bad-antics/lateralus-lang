import os
import re
from pathlib import Path
from typing import Dict, Optional, Tuple

# Module-level cache for standard library signatures and docstrings
_STDLIB_HOVER_CACHE: Optional[Dict[str, Tuple[str, str, str]]] = None

def _load_stdlib_signatures() -> Dict[str, Tuple[str, str, str]]:
    """
    Parses all .ltl files in the stdlib directory once and caches them.
    Returns a dict mapping function name -> (signature, docstring, module_name).
    """
    global _STDLIB_HOVER_CACHE
    if _STDLIB_HOVER_CACHE is not None:
        return _STDLIB_HOVER_CACHE

    cache: Dict[str, Tuple[str, str, str]] = {}
    stdlib_dir = Path(__file__).resolve().parent.parent / 'stdlib'
    
    if not stdlib_dir.is_dir():
        _STDLIB_HOVER_CACHE = cache
        return cache

    # Regex to match function definitions: optional leading spaces, optional pub / async modifiers, fn name
    # e.g., "fn foo", "pub fn bar", "pub async fn baz"
    fn_pattern = re.compile(r'^\s*(?:pub\s+)?(?:async\s+)?fn\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*[\(<]')

    for ltl_path in stdlib_dir.glob('*.ltl'):
        module_name = ltl_path.stem
        try:
            lines = ltl_path.read_text(encoding='utf-8').splitlines()
        except Exception:
            continue

        pending_docs = []
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith('///'):
                # Collect documentation comment line (strip '///' and leading space)
                doc_text = stripped[3:].lstrip()
                pending_docs.append(doc_text)
            elif fn_pattern.match(line):
                match = fn_pattern.match(line)
                if match:
                    fn_name = match.group(1)
                    # Extract the full signature up to the body opening brace '{' or newline
                    sig_line = stripped
                    # If signature spans multiple lines or we want a clean representation, grab until '{'
                    sig_parts = [line.strip()]
                    j = i + 1
                    while j < len(lines) and '{' not in lines[j-1] and not fn_pattern.match(lines[j]) and not lines[j].strip().startswith('///'):
                        # Stop if we hit too many lines or empty line separation
                        if not lines[j].strip():
                            break
                        sig_parts.append(lines[j].strip())
                        if '{' in lines[j]:
                            break
                        j += 1
                    
                    full_sig = " ".join(sig_parts)
                    # Clean trailing '{' if present
                    if full_sig.endswith('{'):
                        full_sig = full_sig[:-1].strip()

                    first_doc = pending_docs[0] if pending_docs else "No documentation available."
                    cache[fn_name] = (full_sig, first_doc, module_name)
            
            # Reset pending docs if we hit a non-doc, non-empty, non-fn line
            if stripped and not stripped.startswith('///') and not fn_pattern.match(line):
                # If it's a comment or other code, clear pending docs
                if not stripped.startswith('--'):
                    pending_docs = []

    _STDLIB_HOVER_CACHE = cache
    return cache


class LanguageServer:
    def __initself(self):
        pass

    def __init__(self):
        self.documents: Dict[str, str] = {}
        # Ensure stdlib is indexed upon LSP server initialization
        _load_stdlib_signatures()

    def did_open(self, uri: str, text: str):
        self.documents[uri] = text

    def did_change(self, uri: str, text: str):
        self.documents[uri] = text

    def get_hover(self, uri: str, line: int, character: int) -> Optional[Dict]:
        """
        Handles textDocument/hover requests.
        Checks builtins, keywords, and cached stdlib functions.
        """
        doc = self.documents.get(uri, "")
        lines = doc.splitlines()
        if line < 0 or line >= len(lines):
            return None

        current_line = lines[line]
        # Extract word around character position
        start = character
        while start > 0 and (current_line[start - 1].isalnum() or current_line[start - 1] == '_'):
            start -= 1
        end = character
        while end < len(current_line) and (current_line[end].isalnum() or current_line[end] == '_'):
            end += 1

        word = current_line[start:end]
        if not word:
            return None

        # 1. Check stdlib cache
        stdlib_cache = _load_stdlib_signatures()
        if word in stdlib_cache:
            sig, docstring, module = stdlib_cache[word]
            markdown_content = f"```lateralus\n{sig}\n```\n\n{docstring}\n\n*Module: `{module}`*"
            return {
                "contents": {
                    "kind": "markdown",
                    "value": markdown_content
                }
            }

        # 2. Check builtins / keywords (existing behavior preserved)
        builtins = {
            "fn": ("keyword", "Function declaration keyword."),
            "pub": ("keyword", "Visibility modifier making items public."),
            "async": ("keyword", "Asynchronous execution modifier."),
            "let": ("keyword", "Variable binding keyword."),
            "match": ("keyword", "Pattern matching control flow keyword."),
            "print": ("builtin", "Built-in printing utility.")
        }

        if word in builtins:
            b_type, b_desc = builtins[word]
            return {
                "contents": {
                    "kind": "markdown",
                    "value": f"```lateralus\n{b_type} {word}\n```\n\n{b_desc}"
                }
            }

        return None
import unittest
from pathlib import Path
from lateralus_lang.lsp import LanguageServer, _load_stdlib_signatures

class TestStdlibHover(unittest.TestCase):
    def setUp(self):
        self.server = LanguageServer()
        self.uri = "file:///test.ltl"
        # Seed a dummy stdlib file or test against actual stdlib if present
        stdlib_dir = Path(__file__).resolve().parent.parent / 'stdlib'
        stdlib_dir.mkdir(exist_ok=True)
        self.sample_ltl = stdlib_dir / '_test_math_sample.ltl'
        self.sample_ltl.write_text(
            "/// Calculates the absolute value of a number.\n"
            "pub fn abs_val(x: Int) -> Int {\n"
            "    if x < 0 { -x } else { x }\n"
            "}\n",
            encoding='utf-8'
        )
        # Clear cache to force reload with our test file
        import lateralus_lang.lsp
        lateralus_lang.lsp._STDLIB_HOVER_CACHE = None

    def tearDown(self):
        if self.sample_ltl.exists():
            self.sample_ltl.unlink()
        import lateralus_lang.lsp
        lateralus_lang.lsp._STDLIB_HOVER_CACHE = None

    def test_stdlib_hover_signature_and_module(self):
        self.server.did_open(self.uri, "let val = abs_val(-5)")
        # Position cursor on 'abs_val' (line 0, char 12)
        hover = self.server.get_hover(self.uri, 0, 12)
        
        self.assertIsNotNone(hover)
        content = hover["contents"]["value"]
        
        self.assertIn("pub fn abs_val(x: Int) -> Int", content)
        self.assertIn("Calculates the absolute value of a number.", content)
        self.assertIn("_test_math_sample", content)

    def test_unknown_word_returns_none(self):
        self.server.did_open(self.uri, "let val = totally_unknown_symbol")
        hover = self.server.get_hover(self.uri, 0, 15)
        self.assertIsNone(hover)

    def test_builtin_keyword_hover_unchanged(self):
        self.server.did_open(self.uri, "pub fn foo() {}")
        hover = self.server.get_hover(self.uri, 0, 0) # 'pub'
        self.assertIsNotNone(hover)
        self.assertIn("pub", hover["contents"]["value"])

if __name__ == '__main__':
    unittest.main()