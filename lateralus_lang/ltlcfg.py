import os
from pathlib import Path

def load_config(path):
    """
    Loads a Lateralus configuration file (.ltlcfg), recursively resolving
    '!include relative/path/to/file.ltlcfg' directives relative to the
    directory of the file containing the include statement.
    """
    resolved_path = Path(path).resolve()
    return _load_config_recursive(resolved_path, set())

def _load_config_recursive(file_path: Path, visited: set) -> dict:
    canonical_path = file_path.resolve()
    if canonical_path in visited:
        return {}
    visited.add(canonical_path)

    if not canonical_path.is_file():
        return {}

    config_data = {}
    current_dir = canonical_path.parent

    content = canonical_path.read_text(encoding='utf-8')
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith('!include'):
            parts = stripped.split(maxsplit=1)
            if len(parts) == 2:
                include_target = parts[1].strip()
                # Remove surrounding quotes if present
                if (include_target.startswith('"') and include_target.endswith('"')) or \
                   (include_target.startswith("'") and include_target.endswith("'")):
                    include_target = include_target[1:-1]

                include_path = Path(include_target)
                if not include_path.is_absolute():
                    include_path = current_dir / include_path

                included_data = _load_config_recursive(include_path, visited)
                _deep_merge(config_data, included_data)
        elif '=' in stripped and not stripped.startswith('#'):
            key, val = stripped.split('=', 1)
            key = key.strip()
            val = val.strip()
            # Basic type parsing or string unquoting
            if (val.startswith('"') and val.endswith('"')) or \
               (val.startswith("'") and val.endswith("'")):
                val = val[1:-1]
            elif val.lower() == 'true':
                val = True
            elif val.lower() == 'false':
                val = False
            else:
                try:
                    if '.' in val:
                        val = float(val)
                    else:
                        val = int(val)
                except ValueError:
                    pass
            _set_nested(config_data, key, val)
        elif stripped.startswith('[') and stripped.endswith(']'):
            # Section header handling if needed, or simple parsing extension point
            pass

    return config_data

def _set_nested(d: dict, key_path: str, value):
    parts = key_path.split('.')
    curr = d
    for part in parts[:-1]:
        if part not in curr or not isinstance(curr[part], dict):
            curr[part] = {}
        curr = curr[part]
    curr[parts[-1]] = value

def _deep_merge(base: dict, overlay: dict):
    for k, v in overlay.items():
        if k in base and isinstance(base[k], dict) and isinstance(v, dict):
            _deep_merge(base[k], v)
        else:
            base[k] = v