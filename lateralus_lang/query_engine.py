import re

def _translate_like_pattern(pattern: str) -> re.Pattern:
    # Escape regex special characters first, then replace SQL wildcards
    escaped = re.escape(pattern)
    # Re-enable SQL wildcards after escaping
    regex_str = escaped.replace(r"\%", ".*").replace(r"\_", ".")
    return re.compile(f"^{regex_str}$", re.IGNORECASE)