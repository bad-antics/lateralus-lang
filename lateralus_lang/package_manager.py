"""
lateralus_lang/package_manager.py - Project manifests and dependency management
"""

import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Dependency:
    name: str
    version: Optional[str] = None
    path: Optional[str] = None
    git: Optional[str] = None


@dataclass
class ProjectManifest:
    name: str
    version: str
    dependencies: Dict[str, Dependency] = field(default_factory=dict)
    dev_dependencies: Dict[str, Dependency] = field(default_factory=dict)

    @classmethod
    def _from_data(cls, data: Dict[str, Any]) -> "ProjectManifest":
        package = data.get("package", {})
        name = package.get("name", "unnamed")
        version = package.get("version", "0.1.0")

        deps = {}
        raw_deps = data.get("dependencies", {})
        for dname, dval in raw_deps.items():
            deps[dname] = _parse_dep(dname, dval)

        dev_deps = {}
        raw_dev_deps = data.get("dev-dependencies", {})
        for dname, dval in raw_dev_deps.items():
            dev_deps[dname] = _parse_dep(dname, dval)

        return cls(name=name, version=version, dependencies=deps, dev_dependencies=dev_deps)


def _parse_dep(name: str, val: Any) -> Dependency:
    if isinstance(val, str):
        return Dependency(name=name, version=val)
    elif isinstance(val, dict):
        return Dependency(
            name=name,
            version=val.get("version"),
            path=val.get("path"),
            git=val.get("git"),
        )
    return Dependency(name=name)


def parse_toml(source: str) -> Dict[str, Any]:
    """
    Lightweight TOML parser for Lateralus package manifests.
    Supports tables [section], key = value (strings, ints, floats, booleans,
    inline tables, and arrays).
    """
    root: Dict[str, Any] = {}
    current_table: Dict[str, Any] = root

    lines = source.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1

        # Skip empty lines and comments
        if not line or line.startswith("#") or line.startswith("--"):
            if line.startswith("#") or line.startswith("--"):
                pass  # comment
            continue

        # Section header: [section] or [dependencies] etc.
        if line.startswith("[") and line.endswith("]"):
            section_name = line[1:-1].strip()
            current_table = _get_or_create_table(root, section_name)
            continue

        # Key-value pair: key = value
        # We need to handle potential multiline values or values containing '='
        if "=" in line:
            # Check if key = value is on this line or spans multiple lines
            parts = line.split("=", 1)
            key = parts[0].strip()
            val_str = parts[1].strip()

            # If val_str starts with '{' or '[', we might need to consume lines until closing '}' or ']'
            if val_str.startswith("{") and not _is_balanced(val_str, "{", "}"):
                val_str, i = _collect_multiline_value(val_str, lines, i, "{", "}")
            elif val_str.startswith("[") and not _is_balanced(val_str, "[", "]"):
                val_str, i = _collect_multiline_value(val_str, lines, i, "[", "]")

            current_table[key] = _parse_toml_value(val_str)

    return root


def _is_balanced(s: str, open_char: str, close_char: str) -> bool:
    depth = 0
    in_string = False
    escape = False
    for char in s:
        if escape:
            escape = False
            continue
        if char == '\\' and in_string:
            escape = True
            continue
        if char in ('"', "'"):
            in_string = not in_string
            continue
        if not in_string:
            if char == open_char:
                depth += 1
            elif char == close_char:
                depth -= 1
    return depth == 0 and s.endswith(close_char)


def _collect_multiline_value(val_str: str, lines: List[str], start_idx: int, open_char: str, close_char: str) -> tuple[str, int]:
    i = start_idx
    while i < len(lines) and not _is_balanced(val_str, open_char, close_char):
        next_line = lines[i].strip()
        i += 1
        if next_line and not next_line.startswith("#") and not next_line.startswith("--"):
            val_str += " " + next_line
    return val_str, i


def _get_or_create_table(root: Dict[str, Any], path: str) -> Dict[str, Any]:
    parts = path.split(".")
    curr = root
    for p in parts:
        p = p.strip()
        if p not in curr:
            curr[p] = {}
        curr = curr[p]
    return curr


def _parse_toml_value(val: str) -> Any:
    val = val.strip()

    # Strip inline comment if present (outside of strings)
    # Simple heuristic: find # or -- not inside quotes
    val = _strip_inline_comment(val)

    # Boolean
    if val.lower() == "true":
        return True
    if val.lower() == "false":
        return False

    # Integer
    if re.match(r"^[+-]?[0-9]+(_[0-9]+)*$", val):
        return int(val.replace("_", ""))

    # Float
    if re.match(r"^[+-]?[0-9]+(_[0-9]+)*\.[0-9]+(_[0-9]+)*([eE][+-]?[0-9]+)?$", val):
        return float(val.replace("_", ""))

    # String (double quoted)
    if val.startswith('"') and val.endswith('"'):
        return val[1:-1]
    # String (single quoted)
    if val.startswith("'") and val.endswith("'"):
        return val[1:-1]

    # Inline table
    if val.startswith("{") and val.endswith("}"):
        return _parse_toml_inline_table(val[1:-1])

    # Array
    if val.startswith("[") and val.endswith("]"):
        return _parse_toml_array(val[1:-1])

    # Fallback to string if no other type matches
    return val


def _strip_inline_comment(val: str) -> str:
    in_string = False
    string_char = None
    escape = False
    i = 0
    while i < len(val):
        char = val[i]
        if escape:
            escape = False
            i += 1
            continue
        if char == '\\' and in_string:
            escape = True
            i += 1
            continue
        if not in_string and char in ('"', "'"):
            in_string = True
            string_char = char
            i += 1
            continue
        if in_string and char == string_char:
            in_string = False
            string_char = None
            i += 1
            continue
        if not in_string:
            if char == '#' or (char == '-' and i + 1 < len(val) and val[i+1] == '-'):
                return val[:i].strip()
        i += 1
    return val


def _parse_toml_inline_table(content: str) -> Dict[str, Any]:
    table: Dict[str, Any] = {}
    content = content.strip()
    if not content:
        return table

    # Split by comma, respecting quotes and nested structures
    pairs = _split_by_comma(content)
    for pair in pairs:
        pair = pair.strip()
        if not pair:
            continue
        if "=" in pair:
            k, v = pair.split("=", 1)
            table[k.strip()] = _parse_toml_value(v.strip())
    return table


def _parse_toml_array(content: str) -> List[Any]:
    arr: List[Any] = []
    content = content.strip()
    if not content:
        return arr

    elements = _split_by_comma(content)
    for elem in elements:
        elem = elem.strip()
        if elem:
            arr.append(_parse_toml_value(elem))
    return arr


def _split_by_comma(content: str) -> List[str]:
    parts = []
    current: List[str] = []
    depth_brace = 0
    depth_bracket = 0
    in_string = False
    string_char = None
    escape = False

    i = 0
    while i < len(content):
        char = content[i]
        if escape:
            current.append(char)
            escape = False
            i += 1
            continue
        if char == '\\' and in_string:
            current.append(char)
            escape = True
            i += 1
            continue
        if not in_string and char in ('"', "'"):
            in_string = True
            string_char = char
            current.append(char)
            i += 1
            continue
        if in_string and char == string_char:
            in_string = False
            string_char = None
            current.append(char)
            i += 1
            continue

        if not in_string:
            if char == '{':
                depth_brace += 1
            elif char == '}':
                depth_brace -= 1
            elif char == '[':
                depth_bracket += 1
            elif char == ']':
                depth_bracket -= 1
            elif char == ',' and depth_brace == 0 and depth_bracket == 0:
                parts.append("".join(current))
                current = []
                i += 1
                continue

        current.append(char)
        i += 1

    if current:
        parts.append("".join(current))
    return parts