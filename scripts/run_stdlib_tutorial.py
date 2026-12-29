#!/usr/bin/env python3
"""Run a stdlib tutorial file with the selected .ltl module inlined.

The compiler does not yet resolve imports of Lateralus stdlib modules when
running Python output. This small runner prepends stdlib/<module>.ltl so the
tutorial example and its pinned vectors execute against the real module.

Usage:
    python scripts/run_stdlib_tutorial.py websocket examples/stdlib_websocket.ltl
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _without_imports(source: str, module: str) -> str:
    """Remove Python-level import lines for the module being inlined."""
    kept: list[str] = []
    for line in source.splitlines():
        stripped = line.strip()
        if module == "" and stripped.startswith("import "):
            continue
        if stripped in {f"import {module}", f"import {module} as {module}"}:
            continue
        if stripped.startswith(f"from stdlib.{module} import "):
            continue
        kept.append(line)
    return "\n".join(kept)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", help="stdlib module name, for example websocket")
    parser.add_argument("script", type=Path, help="tutorial example or vector file")
    args = parser.parse_args()

    module_path = ROOT / "stdlib" / f"{args.module}.ltl"
    script_path = args.script.resolve()
    if not module_path.is_file():
        parser.error(f"unknown stdlib module: {args.module}")
    if not script_path.is_file():
        parser.error(f"file not found: {args.script}")

    module_src = _without_imports(module_path.read_text(encoding="utf-8-sig"), "")
    script_src = _without_imports(script_path.read_text(encoding="utf-8-sig"), args.module)
    combined = module_src + "\n\n" + script_src + "\n"

    pythonpath = os.environ.get("PYTHONPATH", "")
    os.environ["PYTHONPATH"] = str(ROOT) + (os.pathsep + pythonpath if pythonpath else "")

    from lateralus_lang.compiler import Compiler, Target

    result = Compiler().compile_source(combined, str(script_path), target=Target.PYTHON)
    if not result.ok:
        for error in result.errors:
            print(error, file=sys.stderr)
        return 1

    # Compatibility shims for the byte-oriented builtins used by legacy stdlib
    # modules such as websocket.ltl. They are intentionally local to the runner
    # so the tutorial can exercise the module without changing compiler output.
    shims = """
import base64 as _tutorial_b64
import hashlib as _tutorial_hashlib

def bytes_of(value):
    if isinstance(value, str):
        return list(value.encode("utf-8"))
    return list(value)

def crypto_sha1(data):
    return list(_tutorial_hashlib.sha1(bytes(data)).digest())

def base64_encode(data):
    return _tutorial_b64.b64encode(bytes(data)).decode("ascii")
"""
    py_src = result.python_src or ""
    marker = "from __future__ import annotations\n"
    if marker in py_src:
        py_src = py_src.replace(marker, marker + shims, 1)
    else:
        py_src = shims + py_src

    with tempfile.NamedTemporaryFile(
        suffix=".py", mode="w", encoding="utf-8", delete=False
    ) as generated:
        generated.write(py_src)
        generated_path = generated.name
    try:
        proc = subprocess.run([sys.executable, generated_path], check=False)
        return int(proc.returncode)
    finally:
        Path(generated_path).unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
