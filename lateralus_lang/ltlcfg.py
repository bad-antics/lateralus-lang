"""
lateralus_lang/ltlcfg.py - Configuration file parser for LTL (Lateralus)
"""
import re


def parse_ltlcfg(content: str) -> dict:
    """Parse an ltlcfg configuration file content into a dictionary."""
    config = {}
    lines = content.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        # Skip comments and empty lines
        if not line or line.startswith("#") or line.startswith("//"):
            i += 1
            continue

        # Handle sections [section_name]
        if line.startswith("[") and line.endswith("]"):
            section_name = line[1:-1].strip()
            section_dict = {}
            config[section_name] = section_dict
            i += 1
            while i < len(lines):
                subline = lines[i].strip()
                if not subline or subline.startswith("#") or subline.startswith("//"):
                    i += 1
                    continue
                if subline.startswith("[") and subline.endswith("]"):
                    break
                if "=" in subline:
                    key, val = subline.split("=", 1)
                    section_dict[key.strip()] = _parse_value(val.strip())
                i += 1
            continue

        # Top-level key-value pairs
        if "=" in line:
            key, val = line.split("=", 1)
            config[key.strip()] = _parse_value(val.strip())

        i += 1

    return config


def _parse_value(val_str: str):
    """Parse a value string into its appropriate Python type (int, float, bool, list, str)."""
    val_str = val_str.strip()
    if not val_str:
        return ""

    # Boolean
    if val_str.lower() == "true":
        return True
    if val_str.lower() == "false":
        return False

    # Integer
    if re.match(r"^-?\d+$", val_str):
        return int(val_str)

    # Float
    if re.match(r"^-?\d+\.\d+$", val_str):
        return float(val_str)

    # List literal
    if val_str.startswith("[") and val_str.endswith("]"):
        return _parse_list_literal(val_str)

    # String literal (quoted)
    if (val_str.startswith('"') and val_str.endswith('"')) or (
        val_str.startswith("'") and val_str.endswith("'")
    ):
        return _unquote_string(val_str[1:-1])

    return val_str


def _parse_list_literal(val_str: str) -> list:
    """Parse a list literal like [a, b, "c, d"] into a list of parsed values."""
    inner = val_str[1:-1].strip()
    if not inner:
        return []

    items = _split_list_items(inner)
    return [_parse_value(item) for item in items]


def _split_list_items(s: str) -> list:
    """Split a comma-separated list string, respecting quoted strings and escape sequences."""
    items = []
    current = []
    in_str = False
    str_char = None
    escaped = False

    for char in s:
        if in_str:
            if escaped:
                escaped = False
                current.append(char)
            elif char == "\\":
                escaped = True
                current.append(char)
            elif char == str_char:
                in_str = False
                str_char = None
                current.append(char)
            else:
                current.append(char)
        else:
            if char in ('"', "'"):
                in_str = True
                str_char = char
                current.append(char)
            elif char == ",":
                items.append("".join(current).strip())
                current = []
            else:
                current.append(char)

    if current:
        items.append("".join(current).strip())

    return [item for item in items if item]


def _unquote_string(s: str) -> str:
    """Unescape standard escape sequences inside a string literal."""
    # Simple replacement for common escape sequences
    s = s.replace('\\"', '"').replace("\\'", "'").replace("\\\\", "\\")
    s = s.replace("\\n", "\n").replace("\\t", "\t")
    return s