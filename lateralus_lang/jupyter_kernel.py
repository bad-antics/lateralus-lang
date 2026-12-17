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
    "println", "print", "len", "str", "int", "float", "bool",
    "range", "map", "filter", "reduce", "sort", "reverse",
    "keys", "values", "zip", "enumerate", "sum", "min", "max",
    "abs", "sqrt", "pow", "log", "sin", "cos", "tan",
    "push", "pop", "append", "insert", "remove", "contains",
    "split", "join", "trim", "upper", "lower", "replace",
    "sha256", "blake2b", "hmac_sha256", "base64_encode",
    "fft", "solve_ode", "mean", "variance", "correlation",
    "Result", "Option", "Some", "None", "Ok", "Err",
]


# ─────────────────────────────────────────────────────────────────────────────
# Kernel installation
# ─────────────────────────────────────────────────────────────────────────────

def install_kernel(user: bool = True) -> str:
    """Install the LATERALUS Jupyter kernel spec.

    Returns the installation path.
    """
    try:
        from jupyter_client.kernelspec import KernelSpecManager
    except ImportError:
        print("Error: jupyter_client is not installed. Run: pip install jupyter_client", file=sys.stderr)
        sys.exit(1)

    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        spec_dir = Path(tmpdir) / KERNEL_NAME
        spec_dir.mkdir(parents=True, exist_ok=True)

        with open(spec_dir / "kernel.json", "w") as f:
            json.dump(KERNEL_SPEC, f, indent=2)

        # Copy logo files if any exist
        logo_src = Path(__file__).parent / "assets"
        if logo_src.exists():
            for logo in logo_src.glob("logo-*.*"):
                import shutil
                shutil.copy(logo, spec_dir / logo.name)

        ksm = KernelSpecManager()
        path = ksm.install_kernel_spec(str(spec_dir), kernel_name=KERNEL_NAME, user=user)
        return path


# ─────────────────────────────────────────────────────────────────────────────
# Lateralus REPL Core Integration
# ─────────────────────────────────────────────────────────────────────────────

class _JupyterLateralusREPL:
    """Bridges the Jupyter kernel execution model with Lateralus compiler/interpreter."""

    def __init__(self) -> None:
        self._namespace: Dict[str, Any] = {}
        self._execution_count = 0

    def _get_compiler(self) -> Any:
        try:
            from lateralus_lang.compiler import Compiler
            return Compiler()
        except ImportError:
            # Fallback for minimal testing or when imported standalone
            class DummyCompiler:
                def compile_source(self, src: str) -> Any:
                    class DummyResult:
                        ok = True
                        python_src = src
                        errors = []
                    return DummyResult()
            return DummyCompiler()

    def do_execute(self, code: str, silent: bool = False) -> Dict[str, Any]:
        self._execution_count += 1
        compiler = self._get_compiler()

        try:
            result = compiler.compile_source(code)
        except Exception as e:
            return {
                "status": "error",
                "ename": type(e).__name__,
                "evalue": str(e),
                "traceback": traceback.format_exc().splitlines(),
            }

        if not getattr(result, "ok", True):
            err_msgs = getattr(result, "errors", ["Compilation error"])
            return {
                "status": "error",
                "ename": "CompileError",
                "evalue": "\n".join(str(e) for e in err_msgs),
                "traceback": [],
            }

        python_src = getattr(result, "python_src", code)

        if silent:
            return {"status": "ok", "execution_count": self._execution_count}

        try:
            # Execute the compiled python source within the shared namespace
            exec(python_src, self._namespace)
            return {"status": "ok", "execution_count": self._execution_count}
        except Exception as e:
            tb = traceback.format_exc()
            return {
                "status": "error",
                "ename": type(e).__name__,
                "evalue": str(e),
                "traceback": tb.splitlines(),
            }

    def do_complete(self, code: str, cursor_pos: int) -> Dict[str, Any]:
        # Extract word under cursor
        line = code[:cursor_pos]
        words = []
        for w in LATERALUS_KEYWORDS + LATERALUS_BUILTINS + list(self._namespace.keys()):
            words.append(w)

        # Find current token
        import re
        match = re.search(r'([a-zA-Z_][a-zA-Z0-9_]*)$', line)
        token = match.group(1) if match else ""

        matches = [w for w in words if w.startswith(token)] if token else []
        start = cursor_pos - len(token)
        end = cursor_pos

        return {
            "matches": sorted(list(set(matches))),
            "cursor_start": start,
            "cursor_end": end,
            "status": "ok",
        }

    def do_inspect(self, code: str, cursor_pos: int, detail_level: int = 0) -> Dict[str, Any]:
        line = code[:cursor_pos]
        import re
        match = re.search(r'([a-zA-Z_][a-zA-Z0-9_]*)$', line)
        if not match:
            return {"status": "ok", "data": {}, "found": False}

        name = match.group(1)
        doc = f"Lateralus symbol: {name}"
        if name in self._namespace:
            doc = f"Value: {repr(self._namespace[name])}"

        return {
            "status": "ok",
            "found": True,
            "data": {
                "text/plain": doc,
            },
        }


# ─────────────────────────────────────────────────────────────────────────────
# ipykernel subclass implementation
# ─────────────────────────────────────────────────────────────────────────────

_IpykernelKernel = object
try:
    from ipykernel.kernelbase import Kernel
    _IpykernelKernel = Kernel
except ImportError:
    pass


def _make_ipykernel_class() -> Any:
    """Factory creating the IPython Kernel class if ipykernel is available."""
    if _IpykernelKernel is object:
        return None

    class LateralusIPyKernel(_IpykernelKernel):  # type: ignore
        implementation = "Lateralus"
        implementation_version = "1.9.0"
        language = KERNEL_LANGUAGE
        language_version = "1.9"
        language_info = {
            "name": KERNEL_LANGUAGE,
            "mimetype": KERNEL_MIMETYPE,
            "file_extension": KERNEL_FILE_EXT,
            "pygments_lexer": "python",
            "codemirror_mode": KERNEL_CODEMIRROR,
        }
        banner = "LATERALUS v1.9 — Interactive Jupyter Kernel"

        def __init__(self, **kwargs: Any) -> None:
            super().__init__(**kwargs)
            self._ltl = _JupyterLateralusREPL()

        def do_execute(
            self,
            code: str,
            silent: bool,
            store_history: bool = True,
            user_expressions: Optional[Dict[str, Any]] = None,
            allow_stdin: bool = False,
            *,
            execution_count: Optional[int] = None,
        ) -> Dict[str, Any]:
            res = self._ltl.do_execute(code, silent=silent)

            if res["status"] == "error":
                self.send_response(
                    self.iopub_socket,
                    "stream",
                    {"name": "stderr", "text": res["evalue"] + "\n"}
                )
                return {
                    "status": "error",
                    "execution_count": self._ltl._execution_count,
                    "ename": res.get("ename", "Error"),
                    "evalue": res.get("evalue", ""),
                    "traceback": res.get("traceback", []),
                }

            return {
                "status": "ok",
                "execution_count": self._ltl._execution_count,
                "payload": [],
                "user_expressions": {},
            }

        def do_complete(self, code: str, cursor_pos: int) -> Dict[str, Any]:
            return self._ltl.do_complete(code, cursor_pos)

        def do_inspect(self, code: str, cursor_pos: int, detail_level: int = 0, omit_sections: Any = None) -> Dict[str, Any]:
            return self._ltl.do_inspect(code, cursor_pos, detail_level)

    return LateralusIPyKernel


# ─────────────────────────────────────────────────────────────────────────────
# Entry point (kernel runner)
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Lateralus Jupyter Kernel")
    parser.add_argument("--install", action="store_true", help="Install the kernel spec")
    parser.add_argument("--user", action="store_true", default=True, help="Install for user")
    parser.add_argument("-f", type=str, help="IPython connection file")
    args = parser.parse_args()

    if args.install:
        path = install_kernel(user=args.user)
        print(f"Installed Lateralus Jupyter kernel to: {path}")
        sys.exit(0)

    klass = _make_ipykernel_class()
    if klass is None:
        print("Error: ipykernel is not installed. Run: pip install ipykernel", file=sys.stderr)
        sys.exit(1)

    from ipykernel.kernelapp import IPKernelApp
    IPKernelApp.launch_instance(kernel_class=klass)


if __name__ == "__main__":
    main()