import sys
import traceback
from typing import Any, Dict, Optional

try:
    from lateralus_lang.compiler import compile_source
except ImportError:
    try:
        from lateralus_lang.compiler import compile as compile_source
    except ImportError:
        compile_source = None

class NotebookExecutor:
    """Executes Lateralus notebook cells."""

    def __init__(self, kernel_namespace: Optional[Dict[str, Any]] = None) -> None:
        self.kernel_namespace = kernel_namespace if kernel_namespace is not None else {}

    def execute_cell(self, cell: Any) -> None:
        source = cell.source
        cell.outputs = []
        
        try:
            self._run_lateralus(source, cell)
        except Exception as e:
            # Record error properly in cell outputs instead of silent fallback
            tb_str = "".join(traceback.format_exception(type(e), e, e.__traceback__))
            cell.outputs.append(
                type("CellOutput", (), {
                    "output_type": "error",
                    "data": {
                        "etype": type(e).__name__,
                        "evalue": str(e),
                        "traceback": tb_str.splitlines()
                    }
                })()
            )

    def _run_lateralus(self, source: str, cell: Any) -> None:
        if compile_source is not None:
            py_code = compile_source(source)
        else:
            # Fallback to direct import if compiler module structure differs
            from lateralus_lang.compiler import Compiler
            compiler = Compiler()
            if hasattr(compiler, "compile_string"):
                py_code = compiler.compile_string(source)
            elif hasattr(compiler, "compile"):
                py_code = compiler.compile(source)
            else:
                raise RuntimeError("No valid compilation method found on Compiler")

        exec(py_code, self.kernel_namespace)