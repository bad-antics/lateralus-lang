"""
lateralus_lang/jupyter_kernel.py
═════════════════════════════════════════════════════════════════════════════
LATERALUS v1.9 — Jupyter Kernel

A full Jupyter kernel for LATERALUS, enabling interactive notebooks with:
  • Code execution (transpile → Python → exec)
  • Syntax error reporting with rich diagnostics
  • Tab completion for keywords and builtins
  • Inspection (hover-style info for functions)
  • Kernel info and banner

Install:
    python -m lateralus_lang jupyter install

Then select "LATERALUS" from the Jupyter kernel list.

Requires: ipykernel (optional dependency)
═════════════════════════════════════════════════════════════════════════════
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional

# ─────────────────────────────────────────────────────────────────────────────
# Kernel specification (no ipykernel dependency needed)
# ─────────────────────────────────────────────────────────────────────────────

KERNEL_NAME = "lateralus"
KERNEL_DISPLAY_NAME = "LATERALUS"
KERNEL_LANGUAGE = "lateralus"
KERNEL_MIMETYPE = "text/x-lateralus"
KERNEL_FILE_EXT = ".ltl"
KERNEL_CODEMIRROR = "rust"   # closest syntax highlighting mode

KERNEL_SPEC = {
    "argv": [sys.executable, "-m", "lateralus_lang.jupyter_kernel", "-f", "{connection_file}"],
    "display_name": KERNEL_DISPLAY_NAME,
    "language": KERNEL_LANGUAGE,
    "metadata": {
        "debugger": False,
    },
}

LATERALUS_KEYWORDS = [
    "fn", "let", "mut", "const", "return", "if", "else", "elif",
    "while", "for", "in", "loop", "break", "continue", "match",
    "struct", "enum", "impl", "trait", "pub", "import", "from",
    "try", "recover", "ensure", "throw", "yield", "spawn",
    "async", "await", "nursery", "select", "channel", "cancel",
    "macro", "comptime", "derive", "reflect", "foreign",
    "type", "guard", "where", "module", "pass",
    "true", "false", "nil", "self",
    "emit", "probe", "measure",
]

LATERALUS_BUILTINS = [
    "println", "print", "input", "len", "range", "typeof", "sizeof",
    "assert", "panic", "to_str", "to_int", "to_float",
]

# ─────────────────────────────────────────────────────────────────────────────
# Kernel implementation
# ─────────────────────────────────────────────────────────────────────────────

class LateralusKernel:
    """
    A Jupyter kernel for LATERALUS.
    
    This kernel:
    1. Transpiles LATERALUS code to Python
    2. Executes the Python code
    3. Returns results to the Jupyter frontend
    """

    implementation = "lateralus_kernel"
    implementation_version = "1.9.0"
    language = "lateralus"
    language_version = "1.9"
    language_info = {
        "name": "lateralus",
        "version": "1.9",
        "mimetype": "text/x-lateralus",
        "file_extension": ".ltl",
        "codemirror_mode": "rust",
    }
    banner = "LATERALUS v1.9 — Jupyter Kernel"

    def __init__(self, **kwargs):
        self._exec_count = 0
        self._namespace: Dict[str, Any] = {}
        self._kernel_id = kwargs.get("kernel_id", "lateralus-0")

    # ── Core execution ────────────────────────────────────────────────────

    def do_execute(self, code: str, silent: bool = False,
                   store_history: bool = True, user_expressions: Optional[Dict] = None,
                   allow_stdin: bool = False) -> dict:
        """Execute LATERALUS code by transpiling to Python and running it."""
        from lateralus_lang import Compiler, Target

        self._exec_count += 1

        # Transpile to Python
        compiler = Compiler()
        result = compiler.compile_source(code, target=Target.PYTHON, filename="<jupyter>")

        if not result.ok:
            error_msgs = [e.message for e in result.errors[:5]]
            return self._error_reply("CompileError", "\n".join(error_msgs), [])

        # Execute the transpiled Python code
        try:
            exec(result.python_src, self._namespace)
        except Exception as e:
            tb_lines = traceback.format_exception(type(e), e, e.__traceback__)
            return self._error_reply(type(e).__name__, str(e), tb_lines)

        return self._ok_reply()

    # ── Completion ────────────────────────────────────────────────────────

    def do_complete(self, code: str, cursor_pos: int) -> dict:
        """Provide tab completion for keywords and builtins."""
        # Extract the word being completed
        start = cursor_pos
        while start > 0 and (code[start - 1].isalnum() or code[start - 1] == "_"):
            start -= 1
        prefix = code[start:cursor_pos]

        matches = []
        if prefix:
            # Match keywords
            matches.extend(kw for kw in LATERALUS_KEYWORDS if kw.startswith(prefix))
            # Match builtins
            matches.extend(b for b in LATERALUS_BUILTINS if b.startswith(prefix))
            # Match user-defined names
            matches.extend(name for name in self._namespace if name.startswith(prefix))

        return {
            "status": "ok",
            "matches": sorted(set(matches)),
            "cursor_start": start,
            "cursor_end": cursor_pos,
            "metadata": {},
        }

    # ── Inspection ────────────────────────────────────────────────────────

    def do_inspect(self, code: str, cursor_pos: int, detail_level: int = 0) -> dict:
        """Provide hover-style information for functions and variables."""
        # Extract the word being inspected
        start = cursor_pos
        while start > 0 and (code[start - 1].isalnum() or code[start - 1] == "_"):
            start -= 1
        end = cursor_pos
        while end < len(code) and (code[end].isalnum() or code[end] == "_"):
            end += 1
        word = code[start:end]

        info = ""

        # Check if it's a keyword
        if word in LATERALUS_KEYWORDS:
            info = f"**{word}** — LATERALUS keyword"

        # Check if it's a builtin
        elif word in LATERALUS_BUILTINS:
            info = f"**{word}** — LATERALUS builtin function"

        # Check if it's in the namespace
        elif word in self._namespace:
            obj = self._namespace[word]
            info = f"**{word}** : {type(obj).__name__} = {repr(obj)[:200]}"

        if info:
            return {
                "status": "ok",
                "found": True,
                "data": {"text/plain": info},
            }
        return {"status": "ok", "found": False, "data": {}}

    def do_is_complete(self, code: str) -> dict:
        """Check if a code cell is syntactically complete."""
        from lateralus_lang.lexer import Lexer, TK

        stripped = code.strip()
        if not stripped:
            return {"status": "incomplete", "indent": ""}

        # Use the lexer to count delimiter tokens (ignoring strings/comments)
        try:
            lexer = Lexer(code)
            tokens = lexer.tokenize()
            
            # Count delimiter tokens
            paren_depth = 0
            brace_depth = 0
            bracket_depth = 0
            
            for token in tokens:
                if token.kind == TK.LPAREN:
                    paren_depth += 1
                elif token.kind == TK.RPAREN:
                    paren_depth -= 1
                elif token.kind == TK.LBRACE:
                    brace_depth += 1
                elif token.kind == TK.RBRACE:
                    brace_depth -= 1
                elif token.kind == TK.LBRACKET:
                    bracket_depth += 1
                elif token.kind == TK.RBRACKET:
                    bracket_depth -= 1
            
            # If any delimiter is unclosed, code is incomplete
            if paren_depth > 0 or brace_depth > 0 or bracket_depth > 0:
                return {"status": "incomplete", "indent": "    "}
            
            return {"status": "complete"}
        except Exception:
            # If lexer fails, assume complete (will be caught during execution)
            return {"status": "complete"}

    # ── Helper methods ────────────────────────────────────────────────────

    def _ok_reply(self) -> dict:
        return {
            "status": "ok",
            "execution_count": self._exec_count,
            "payload": [],
            "user_expressions": {},
        }

    def _error_reply(self, ename: str, evalue: str,
                     traceback_lines: List[str]) -> dict:
        return {
            "status": "error",
            "execution_count": self._exec_count,
            "ename": ename,
            "evalue": evalue,
            "traceback": traceback_lines,
        }


# ─────────────────────────────────────────────────────────────────────────────
# IPython adapter (for when ipykernel is available)
# ─────────────────────────────────────────────────────────────────────────────

try:
    from ipykernel.kernelbase import Kernel

    class LateralusIPKernel(Kernel):
        """IPython-compatible kernel wrapper."""
        implementation = "lateralus_kernel"
        implementation_version = "1.9.0"
        language = "lateralus"
        language_version = "1.9"
        language_info = LateralusKernel.language_info
        banner = LateralusKernel.banner

        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self._ltl = LateralusKernel(**kwargs)

        def do_execute(self, code, silent, store_history=True,
                      user_expressions=None, allow_stdin=False):
            return self._ltl.do_execute(code, silent, store_history,
                                       user_expressions, allow_stdin)

        def do_complete(self, code, cursor_pos):
            return self._ltl.do_complete(code, cursor_pos)

        def do_inspect(self, code, cursor_pos, detail_level=0):
            return self._ltl.do_inspect(code, cursor_pos, detail_level)

        def do_is_complete(self, code):
            return self._ltl.do_is_complete(code)

except ImportError:
    # ipykernel not available; standalone kernel only
    pass


# ─────────────────────────────────────────────────────────────────────────────
# Kernel installation
# ─────────────────────────────────────────────────────────────────────────────

def install_kernel_spec(user: bool = True) -> str:
    """Install the LATERALUS kernel spec for Jupyter."""
    import tempfile
    import shutil

    try:
        from jupyter_client.kernelspec import KernelSpecManager
    except ImportError:
        raise RuntimeError("jupyter_client is required to install kernel specs")

    with tempfile.TemporaryDirectory() as tmpdir:
        kernel_json_path = Path(tmpdir) / "kernel.json"
        kernel_json_path.write_text(json.dumps(KERNEL_SPEC, indent=2))

        ksm = KernelSpecManager()
        install_path = ksm.install_kernel_spec(
            tmpdir, kernel_name=KERNEL_NAME, user=user
        )

    return install_path


# ─────────────────────────────────────────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────────────────────────────────────────

def main():
    """Launch the LATERALUS Jupyter kernel."""
    try:
        from ipykernel.kernelapp import IPKernelApp
        IPKernelApp.launch_instance(kernel_class=LateralusIPKernel)
    except ImportError:
        print("Error: ipykernel is required to run the Jupyter kernel.")
        print("Install it with: pip install ipykernel")
        sys.exit(1)


if __name__ == "__main__":
    main()
