# -*- coding: utf-8 -*-
"""
Lateralus Language CLI Entry Point
"""

import sys
import os
import argparse
from pathlib import Path

from lateralus_lang.compiler import compile_source, CompileResult

# --- Test runner template injected when running `lateralus test` ---
runner = """
import sys
import traceback

_passed = 0
_failed = 0

def assert_eq(a, b):
    assert a == b, f"Assertion failed: {a!r} != {b!r}"

def assert_true(cond):
    assert cond, "Assertion failed: expected true"

def assert_false(cond):
    assert not cond, "Assertion failed: expected false"

# User tests are executed below
"""

def main():
    parser = argparse.ArgumentParser(prog="lateralus", description="Lateralus Language toolchain")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Test subcommand
    test_parser = subparsers.add_parser("test", help="Run tests in a Lateralus file")
    test_parser.add_argument("file", type=str, help="Path to the .ltl test file")

    # Compile subcommand
    compile_parser = subparsers.add_parser("compile", help="Compile a Lateralus source file")
    compile_parser.add_argument("file", type=str, help="Path to the .ltl source file")
    compile_parser.add_argument("-o", "--output", type=str, help="Output file path")

    args = parser.parse_args()

    if args.command == "compile":
        path = Path(args.file)
        if not path.exists():
            print(f"Error: file not found: {path}", file=sys.stderr)
            sys.exit(1)
        source = path.read_text(encoding="utf-8")
        try:
            result = compile_source(source)
            out_path = args.output or str(path.with_suffix(".py"))
            Path(out_path).write_text(result.python_src, encoding="utf-8")
            print(f"Compiled successfully to {out_path}")
        except Exception as e:
            print(f"Compilation error: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.command == "test":
        path = Path(args.file)
        if not path.exists():
            print(f"Error: file not found: {path}", file=sys.stderr)
            sys.exit(1)
        source = path.read_text(encoding="utf-8")
        try:
            result = compile_source(source)
            py_src = result.python_src + "\n" + runner
            
            # Execute generated test suite in a local namespace
            namespace = {}
            exec(py_src, namespace)
            
            # Find and run any function starting with test_
            test_funcs = [name for name in namespace if name.startswith("test_")]
            passed = 0
            failed = 0
            
            for tf in test_funcs:
                try:
                    namespace[tf]()
                    print(f"  \u2713  {tf}  (0.00ms)")
                    passed += 1
                except Exception as ex:
                    print(f"  \u2717  {tf}  - {ex}")
                    failed += 1
            
            print(f"\\n  {passed} passed  {failed} failed")
            if failed > 0:
                sys.exit(1)
        except Exception as e:
            print(f"Test runner error: {e}", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()