"""
lateralus_lang/ltlcfg.py
LATERALUS Configuration Language (.ltlcfg)

A typed, schematized configuration language that compiles to Python dicts.
Inspired by TOML but with LATERALUS-style types, inline validation, and
computed fields.

File format example:
---
[server]
host: str = "localhost"
port: int = 8080
debug: bool = false
workers: int = 4  # must be > 0

[database]
url: str = "sqlite:///db.ltldb"
pool_size: int = 5
timeout: float = 30.0

[logging]
level: str = "INFO"  # one of: DEBUG, INFO, WARN, ERROR
output: list[str] = ["stdout", "/var/log/app.log"]

[features]
enable_reactive: bool = true
max_pipeline_depth: int = 256
---

Supports:
  - Sections ([section_name])
  - Typed fields (name: type = value)
  - Comments (# ...)
  - Multiline strings (triple-quoted: \"\"\"...\"\"\")
  - Lists ([a, b, c])
  - Nested config (dot-notation: server.host)
  - Environment variable substitution (${ENV_VAR})
  - Include directives (!include other.ltlcfg)
  - Schema validation (TypeSchema)
  - Computed fields (derived: = base * 2)
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional, Union

# ---------------------------------------------------------------------------
# Type system for config values
# ---------------------------------------------------------------------------

class ConfigType:
    """Primitive config types."""
    STR   = "str"
    INT   = "int"
    FLOAT = "float"
    BOOL  = "bool"
    LIST  = "list"
    DICT  = "dict"
    ANY   = "any"

    @staticmethod
    def coerce(value_str: str, type_name: str) -> Any:
        """Coerce a string value to the target type."""
        type_name = type_name.strip()

        if type_name == "str":
            return value_str.strip('"\'')

        if type_name == "int":
            try:
                return int(value_str.strip())
            except ValueError:
                raise ConfigError(f"Cannot coerce {value_str!r} to int")

        if type_name == "float":
            try:
                return float(value_str.strip())
            except ValueError:
                raise ConfigError(f"Cannot coerce {value_str!r} to float")

        if type_name == "bool":
            v = value_str.strip().lower()
            if v in ("true", "yes", "on", "1"):
                return True
            if v in ("false", "no", "off", "0"):
                return False
            raise ConfigError(f"Cannot coerce {value_str!r} to bool")

        if type_name.startswith("list"):
            return _parse_list_literal(value_str)

        return value_str


class ConfigError(Exception):
    """Raised when config parsing or validation fails."""
    pass


# ---------------------------------------------------------------------------
# Helper functions for parsing values
# ---------------------------------------------------------------------------

def _parse_list_literal(value_str: str) -> list[Any]:
    """Parse a list literal like [a, b, c] into a Python list."""
    value_str = value_str.strip()
    if not (value_str.startswith("[") and value_str.endswith("]")):
        raise ConfigError(f"Invalid list literal: {value_str!r}")
    
    inner = value_str[1:-1].strip()
    if not inner:
        return []
    
    # Simple comma-separated split respecting basic quotes/brackets
    items = []
    current = []
    in_quote = False
    quote_char = ""
    depth = 0
    
    for char in inner:
        if in_quote:
            current.append(char)
            if char == quote_char:
                in_quote = False
        else:
            if char in ('"', "'"):
                in_quote = True
                quote_char = char
                current.append(char)
            elif char in ('[', '{', '('):
                depth += 1
                current.append(char)
            elif char in (']', '}', ')'):
                depth -= 1
                current.append(char)
            elif char == ',' and depth == 0:
                items.append("".join(current).strip())
                current = []
            else:
                current.append(char)
        
        if current:
            pass
    if current:
        items.append("".join(current).strip())
        
    return [_parse_value(item) for item in items if item]


def _parse_value(raw: str, type_hint: Optional[str] = None) -> Any:
    """Parse a raw string config value, optionally coerced to a type hint."""
    raw = raw.strip()

    # Explicit type hint takes precedence over auto-inference if provided
    if type_hint:
        return ConfigType.coerce(raw, type_hint)

    # Auto-inference branches when no explicit type hint is given
    # Quoted string
    if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
        return raw[1:-1]

    # Boolean
    lower = raw.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False

    # None / null
    if lower in ("none", "null", "nil"):
        return None

    # Integer
    if re.match(r"^[+-]?[0-9]+$", raw):
        return int(raw)

    # Float
    if re.match(r"^[+-]?[0-9]*\.[0-9]+([eE][+-]?[0-9]+)?$", raw):
        return float(raw)

    # List literal
    if raw.startswith("[") and raw.endswith("]"):
        return _parse_list_literal(raw)

    # Default fallback: return raw string
    return raw