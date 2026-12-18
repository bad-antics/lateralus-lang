"""
Lateralus code formatter (ltlfmt).
Formats Lateralus source code according to the canonical style guide.
"""

import re
import sys

def _normalize_trailing_commas(code: str) -> str:
    """Ensure consistency in trailing commas for multi-line structs/lists."""
    lines = code.splitlines()
    normalized = []
    
    # Keywords that represent statements rather than struct fields or collection elements
    statement_keywords = ("return", "break", "continue", "throw")
    
    for i, line in enumerate(lines):
        stripped = line.strip()
        # Check if this line is followed by a closing bracket/brace/paren
        if i + 1 < len(lines):
            next_stripped = lines[i + 1].strip()
            if next_stripped in ("}", "]", ")") and stripped:
                # Do not append a trailing comma if the line is already terminated by a comma or semicolon,
                # or if it is a control flow statement / return statement.
                is_statement = any(stripped.startswith(kw + " ") or stripped == kw for kw in statement_keywords)
                if not stripped.endswith((",", ";", "{", "[", "(")) and not is_statement:
                    line = line + ","
        normalized.append(line)
    return "\n".join(normalized) + ("\n" if code.endswith("\n") else "")

def format_source(source: str, max_line: int = 100) -> str:
    """Format Lateralus source code."""
    # Basic indentation and spacing normalization passes
    lines = source.splitlines()
    formatted_lines = []
    indent_level = 0
    indent_str = "    "

    for line in lines:
        stripped = line.strip()
        if not stripped:
            formatted_lines.append("")
            continue

        if stripped.startswith("}") or stripped.startswith("]") or stripped.startswith(")"):
            indent_level = max(0, indent_level - 1)

        formatted_lines.append(indent_str * indent_level + stripped)

        # Count braces to adjust indent for next line
        open_count = stripped.count("{") - stripped.count("}")
        open_count += stripped.count("[") - stripped.count("]")
        open_count += stripped.count("(") - stripped.count(")")
        
        if open_count > 0:
            indent_level += open_count

    result = "\n".join(formatted_lines)
    if source.endswith("\n"):
        result += "\n"

    return _normalize_trailing_commas(result)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Lateralus Code Formatter")
    parser.add_argument("file", help="Path to .ltl file to format")
    parser.add_argument("--max-line", type=int, default=100, help="Maximum line length")
    args = parser.parse_args()

    try:
        with open(args.file, "r", encoding="utf-8") as f:
            content = f.read()
        formatted = format_source(content, max_line=args.max_line)
        with open(args.file, "w", encoding="utf-8") as f:
            f.write(formatted)
        print(f"Successfully formatted {args.file}")
    except Exception as e:
        print(f"Error formatting {args.file}: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()