"""
Lateralus Language Formatter (ltlfmt)
"""
import sys
import difflib
from pathlib import Path

def format_source(source: str) -> str:
    """Format Lateralus source code."""
    # Standardize line endings and trailing whitespace
    lines = source.splitlines()
    formatted_lines = [line.rstrip() for line in lines]
    
    # Ensure single trailing newline
    formatted = "\n".join(formatted_lines)
    if formatted:
        formatted += "\n"
    return formatted

def compute_diff(original: str, formatted: str, filename: str = "stdin") -> str:
    """Compute unified diff between original and formatted source."""
    orig_lines = original.splitlines(keepends=True)
    fmt_lines = formatted.splitlines(keepends=True)
    diff = difflib.unified_diff(
        orig_lines,
        fmt_lines,
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
    )
    return "".join(diff)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Lateralus code formatter")
    parser.add_argument("files", nargs="*", type=Path, help="Files to format")
    parser.add_argument("--check", action="store_true", help="Check if files are formatted")
    parser.add_argument("--diff", action="store_true", help="Display unified diff of changes")
    
    args = parser.parse_args()
    
    if not args.files:
        # Read from stdin if no files provided
        original = sys.stdin.read()
        formatted = format_source(original)
        if original != formatted:
            if args.diff or args.check:
                diff_output = compute_diff(original, formatted, "stdin")
                sys.stdout.write(diff_output)
            if not args.check:
                sys.stdout.write(formatted)
            sys.exit(1)
        return

    has_error = False
    for filepath in args.files:
        if not filepath.exists():
            print(f"Error: file not found: {filepath}", file=sys.stderr)
            has_error = True
            continue
            
        original = filepath.read_text(encoding="utf-8")
        formatted = format_source(original)
        
        if original != formatted:
            if args.diff or args.check:
                diff_output = compute_diff(original, formatted, str(filepath))
                sys.stdout.write(diff_output)
            
            if args.check:
                has_error = True
            else:
                if not args.diff:
                    # If not just checking or diffing, write changes back
                    filepath.write_text(formatted, encoding="utf-8")
                    print(f"Formatted {filepath}")
                else:
                    # When --check and --diff are combined, we also want to signal failure via exit code
                    has_error = True

    if has_error:
        sys.exit(1)

if __name__ == "__main__":
    main()