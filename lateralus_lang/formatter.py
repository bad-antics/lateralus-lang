# -*- coding: utf-8 -*-
"""
Lateralus code formatter and linter.
"""

import os
import sys
import difflib
from pathlib import Path

def discover_files(inputs):
    """
    Discover all .ltl files from the given list of input paths (files or directories),
    ensuring that each file is processed exactly once, even if specified multiple times
    or overlapping via directories and explicit file paths.
    """
    files = []
    for inp in inputs:
        path = Path(inp)
        if path.is_file():
            files.append(path.resolve())
        elif path.is_dir():
            for p in path.rglob("*.ltl"):
                if p.is_file():
                    files.append(p.resolve())
    
    # Deduplicate while preserving order
    return list(dict.fromkeys(files))

def format_content(content):
    """
    Format Lateralus source content.
    (Stub / core formatter logic for demonstration of the fix integration)
    """
    # Strip trailing whitespace from lines for formatting demonstration
    lines = content.splitlines(keepends=True)
    new_lines = []
    for line in lines:
        # Preserve line ending while stripping trailing spaces
        if line.endswith('\r\n'):
            new_lines.append(line.rstrip(' \t\r\n') + '\r\n')
        elif line.endswith('\n'):
            new_lines.append(line.rstrip(' \t\n') + '\n')
        else:
            new_lines.append(line.rstrip(' \t'))
    return "".join(new_lines)

def diff_file(file_path):
    """
    Generate unified diff for a file path.
    """
    original = file_path.read_text(encoding='utf-8')
    formatted = format_content(original)
    if original == formatted:
        return ""
    
    rel_path = file_path.name
    diff = difflib.unified_diff(
        original.splitlines(keepends=True),
        formatted.splitlines(keepends=True),
        fromfile=f"a/{rel_path}",
        tofile=f"b/{rel_path}",
        n=3
    )
    return "".join(diff)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Lateralus Formatter")
    parser.add_argument("--diff", action="store_true", help="Generate diff output")
    parser.add_argument("inputs", nargs="+", help="Files or directories to format")
    args = parser.parse_args()

    files = discover_files(args.inputs)
    
    if args.diff:
        diff_output = []
        for f in files:
            d = diff_file(f)
            if d:
                diff_output.append(d)
        if diff_output:
            sys.stdout.write("".join(diff_output))
            sys.exit(1)
        sys.exit(0)
    else:
        for f in files:
            original = f.read_text(encoding='utf-8')
            formatted = format_content(original)
            if original != formatted:
                f.write_text(formatted, encoding='utf-8')
        sys.exit(0)

if __name__ == "__main__":
    main()