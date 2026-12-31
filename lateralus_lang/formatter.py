import io
from pathlib import Path

def format_file(file_path: Path, diff: bool = False) -> bool:
    """Format a Lateralus source file. If diff is True, print unified diff instead of writing."""
    original_bytes = file_path.read_bytes()
    original = original_bytes.decode("utf-8")
    
    # Perform formatting transformations here (placeholder for actual formatting logic)
    formatted = _apply_formatting(original)
    
    if original == formatted:
        return True

    if diff:
        import difflib
        original_lines = io.StringIO(original).readlines()
        formatted_lines = io.StringIO(formatted).readlines()
        diff_lines = difflib.unified_diff(
            original_lines,
            formatted_lines,
            fromfile=f"a/{file_path}",
            tofile=f"b/{file_path}",
            lineterm=""
        )
        print("".join(diff_lines))
        return False
    else:
        file_path.write_bytes(formatted.encode("utf-8"))
        return False

def _apply_formatting(content: str) -> str:
    """Apply formatting rules to Lateralus source code."""
    # Strip trailing whitespace from lines while preserving line endings safely
    lines = io.StringIO(content).readlines()
    new_lines = [line.rstrip() + "\n" if line.endswith("\n") else line.rstrip() for line in lines]
    return "".join(new_lines)