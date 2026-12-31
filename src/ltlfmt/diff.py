import difflib
from pathlib import Path

def generate_diff(original: str, formatted: str, filename: str = "file.ltl") -> str:
    """Generate a unified diff between original and formatted content,

    ensuring all newlines are normalized to LF (\n) to prevent git apply
    failures on Windows environments.
    """
    # Normalize input line endings to LF to avoid mixed or CRLF diff outputs
    orig_lines = original.replace("\r\n", "\n").splitlines(keepends=True)
    fmt_lines = formatted.replace("\r\n", "\n").splitlines(keepends=True)

    diff_iter = difflib.unified_diff(
        orig_lines,
        fmt_lines,
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
        lineterm=""
    )
    
    # Rejoin with explicit LF newlines and ensure final newline
    diff_str = "\n".join(diff_iter)
    if diff_str and not diff_str.endswith("\n"):
        diff_str += "\n"
        
    return diff_str