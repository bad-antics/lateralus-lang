from pathlib import Path
import os
import sys

def format_file(file_path: Path, check: bool = False) -> bool:
    """Formats a single Lateralus source file or checks if it's formatted.
    Returns True if formatted/no-changes, False if changes needed (when check=True).
    """
    path = Path(file_path)
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return False

    original_content = path.read_text(encoding="utf-8")
    
    # Example formatting logic normalization (placeholder for actual formatting logic)
    formatted_content = original_content.replace("\r\n", "\n")
    
    if check:
        return original_content == formatted_content
    else:
        if original_content != formatted_content:
            path.write_text(formatted_content, encoding="utf-8")
        return True

def run_fmt(target_paths: list[str], check: bool = False) -> int:
    """Runs the formatter across explicit files and directories, correctly handling case-insensitive .LTL extensions."""
    files_to_process = []
    
    for target in target_paths:
        p = Path(target)
        if p.is_file():
            files_to_process.append(p)
        elif p.is_dir():
            # Recursively walk directory and find files ending with .ltl case-insensitively
            for root, _, filenames in os.walk(p):
                for filename in filenames:
                    if filename.lower().endswith(".ltl"):
                        files_to_process.append(Path(root) / filename)
        else:
            print(f"Warning: target does not exist or is not supported: {target}", file=sys.stderr)

    has_error = False
    for file_path in files_to_process:
        is_ok = format_file(file_path, check=check)
        if check and not is_ok:
            print(f"Check failed: {file_path} is not properly formatted.")
            has_error = True

    return 1 if has_error else 0