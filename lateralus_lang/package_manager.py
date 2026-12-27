# -*- coding: utf-8 -*-
"""
Lateralus Package Manager Module
Provides TOML manifest parsing, writing, and package operations.
"""

from __future__ import annotations

import json
from typing import Any, Dict


def parse_toml(content: str) -> Dict[str, Any]:
    """Parse a TOML string into a dictionary."""
    # Fallback/standard TOML parsing implementation
    try:
        import tomllib
        return tomllib.loads(content)
    except ImportError:
        # Simple fallback if tomllib isn't available (Python < 3.11)
        import json
        # If it happens to be JSON or simple key-values
        try:
            return json.loads(content)
        except Exception:
            pass
    
    result = {}
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if '=' in line:
            key, val = line.split('=', 1)
            key = key.strip()
            val = val.strip()
            # Basic string unquoting
            if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                val = val[1:-1]
            result[key] = val
    return result


def write_toml(data: Dict[str, Any]) -> str:
    """
    Serialize a dictionary into a TOML string, ensuring literal backslashes,
    quotes, and special characters are correctly escaped according to TOML specifications.
    """
    lines = []
    for key, value in data.items():
        # Ensure key is a valid TOML key representation
        safe_key = json.dumps(str(key))
        if safe_key.startswith('"') and safe_key.endswith('"'):
            # If it's a simple identifier, we can keep it unquoted if desired, 
        # but using quoted/escaped keys or proper string formatting ensures safety.
            pass

        if isinstance(value, str):
            # json.dumps escapes backslashes, quotes, newlines, etc. correctly for double-quoted strings
            encoded_val = json.dumps(value)
            lines.append(f"{key} = {encoded_val}")
        elif isinstance(value, bool):
            lines.append(f"{key} = {'true' if value else 'false'}")
        elif isinstance(value, (int, float)):
            lines.append(f"{key} = {value}")
        elif isinstance(value, dict):
            # Inline table or nested section - simplified support
            items_str = ", ".join(f"{k} = {json.dumps(v) if isinstance(v, str) else v}" for k, v in value.items())
            lines.append(f"{key} = {{{items_str}}}")
        elif isinstance(value, list):
            formatted_list = []
            for item in value:
                if isinstance(item, str):
                    formatted_list.append(json.dumps(item))
                else:
                    formatted_list.append(str(item))
            lines.append(f"{key} = [{', '.join(formatted_list)}]")
        else:
            lines.append(f"{key} = {json.dumps(str(value))}")

    return "\n".join(lines) + ("\n" if lines else "")