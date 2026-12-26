# -*- coding: utf-8 -*-
"""
Lateralus Language Linter (ltllint)
Provides static analysis, unused import detection, and code style checks.
"""

import os
import re
import sys
from pathlib import Path

# Built-in or standard library modules for Lateralus
KNOWN_MODULES = {
    "math", "io", "net", "os", "json", "http", "crypto", "sync", 
    "time", "regex", "futures", "channel", "process", "db", "auth"
}

def lint_file(filepath: Path) -> list:
    """Run all linter checks on a single Lateralus source file."""
    try:
        content = filepath.read_text(encoding="utf-8")
    except Exception as e:
        return [f"{filepath}:0:0: error: Could not read file: {e}"]

    lines = content.splitlines()
    diagnostics = []

    diagnostics.extend(_check_unused_imports(filepath, lines))
    diagnostics.extend(_check_duplicate_import(filepath, lines))
    diagnostics.extend(_check_style_guidelines(filepath, lines))

    return diagnostics

def _check_unused_imports(filepath: Path, lines: list) -> list:
    """Detect imported modules that are never referenced in the file."""
    diagnostics = []
    imported_modules = {}  # mod_name -> line_num

    # First pass: collect imports supporting arbitrary whitespace after import/from
    for idx, line in enumerate(lines):
        stripped = line.strip()
        match = re.match(r"^(?:import|from)\s+([a-zA-Z_][a-zA-Z0-9_]*)", stripped)
        if match:
            mod_name = match.group(1)
            imported_modules[mod_name] = idx + 1

    if not imported_modules:
        return diagnostics

    # Second pass: check references in the rest of the file
    full_text = "\n" + "\n".join(lines) + "\n"
    for mod_name, line_num in imported_modules.items():
        # Match word boundary usage of module name, e.g. mod_name.something or just mod_name
        pattern = rf"\b{mod_name}\b"
        # Count occurrences; if it's only found in the import line, it's unused.
        # To be precise, let's count total matches vs matches outside the import line.
        matches = list(re.finditer(pattern, full_text))
        
        # Check if used outside of its declaration line
        used = False
        for m in matches:
            # Determine line number of match
            match_line = full_text.count("\n", 0, m.start()) + 1
            if match_line != line_num:
                used = True
                break

        if not used:
            diagnostics.append(f"{filepath}:{line_num}:1: warning: unused-import '{mod_name}'")

    return diagnostics

def _check_duplicate_import(filepath: Path, lines: list) -> list:
    """Detect duplicate imports of the same module in a single file."""
    diagnostics = []
    seen_imports = {}

    for idx, line in enumerate(lines):
        stripped = line.strip()
        match = re.match(r"^(?:import|from)\s+([a-zA-Z_][a-zA-Z0-9_]*)", stripped)
        if match:
            mod_name = match.group(1)
            line_num = idx + 1
            if mod_name in seen_imports:
                orig_line = seen_imports[mod_name]
                diagnostics.append(f"{filepath}:{line_num}:1: warning: duplicate-import '{mod_name}' (first declared on line {orig_line})")
            else:
                seen_imports[mod_name] = line_num

    return diagnostics

def _check_style_guidelines(filepath: Path, lines: list) -> list:
    """Check basic style guidelines like line length."""
    diagnostics = []
    for idx, line in enumerate(lines):
        if len(line) > 120:
            diagnostics.append(f"{filepath}:{idx + 1}:121: warning: line exceeds 120 characters")
    return diagnostics

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 linter.py <file_or_dir_path> [...]", file=sys.stderr)
        sys.exit(1)

    paths = [Path(p) for p in sys.argv[1:]]
    all_diagnostics = []

    for path in paths:
        if path.is_file():
            if path.suffix == ".ltl" or path.name.endswith(".ltl"):
                all_diagnostics.extend(lint_file(path))
        elif path.is_dir():
            for subpath in path.rglob("*.ltl"):
                all_diagnostics.extend(lint_file(subpath))

    for diag in all_diagnostics:
        print(diag)

    if all_diagnostics:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()