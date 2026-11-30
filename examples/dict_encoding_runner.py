#!/usr/bin/env python3
"""
examples/dict_encoding_runner.py — Python runner for the dict encoding example & tutorial tests
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from lateralus_lang.compiler import Compiler, Target

def main():
    ex_path = pathlib.Path(__file__).parent / "dict_encoding_demo.ltl"
    source = ex_path.read_text(encoding="utf-8")
    
    # Resolve import or bundle stdlib
    stdlib_path = pathlib.Path(__file__).parent.parent / "stdlib" / "dict_encoding.ltl"
    stdlib_source = stdlib_path.read_text(encoding="utf-8")
    
    full_src = stdlib_source + "\n\n" + source.replace('import "stdlib/dict_encoding.ltl"', '')
    
    r = Compiler().compile_source(full_src, target=Target.PYTHON, filename="dict_encoding_demo.ltl")
    if not r.ok:
        print("Compilation failed:", file=sys.stderr)
        for err in r.errors:
            print(f"  {err.message}", file=sys.stderr)
        sys.exit(1)
        
    ns = {"io": sys.modules[__name__]} # dummy io or sys.stdout wrapper
    # define print helper
    print("Executing compiled Lateralus dict encoding demo in Python VM/transpiler target:")
    exec(r.python_src, ns)
    if "main" in ns:
        ns["main"]()

if __name__ == "__main__":
    main()