class Config:
    def __init__(self, data: dict):
        self._data = data
        for section, fields in data.items():
            if section == "_data" or hasattr(type(self), section):
                # Keep reserved names available via mapping access without shadowing the API.
                continue
            if isinstance(fields, dict):
                object.__setattr__(self, section, Config(fields))
            else:
                object.__setattr__(self, section, fields)

    def get(self, path: str, default=None):
        parts = path.split(".")
        current = self
        for part in parts:
            if isinstance(current, Config):
                if hasattr(current, "_data") and part in current._data:
                    current = current._data[part]
                elif hasattr(current, part):
                    current = getattr(current, part)
                else:
                    return default
            elif isinstance(current, dict):
                if part in current:
                    current = current[part]
                else:
                    return default
            else:
                return default
        if isinstance(current, dict):
            return Config(current)
        return current

    def to_dict(self) -> dict:
        result = {}
        for k, v in self._data.items():
            if isinstance(v, Config):
                result[k] = v.to_dict()
            elif isinstance(v, dict):
                result[k] = {
                    sub_k: sub_v.to_dict() if isinstance(sub_v, Config) else sub_v
                    for sub_k, sub_v in v.items()
                }
            else:
                result[k] = v
        return result

    def __repr__(self):
        return f"Config({self._data!r})"


def parse_config(content: str) -> Config:
    data = {}
    current_section = None
    
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("//") or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current_section = line[1:-1].strip()
            data[current_section] = {}
        elif "=" in line:
            if current_section is None:
                current_section = "default"
                if current_section not in data:
                    data[current_section] = {}
            key, val = line.split("=", 1)
            # Handle type annotations if present (e.g. key: type = val)
            key = key.split(":")[0].strip()
            val = val.strip()
            
            # Parse basic types
            parsed_val = val
            if val.lower() == "true":
                parsed_val = True
            elif val.lower() == "false":
                parsed_val = False
            elif val.startswith('"') and val.endswith('"'):
                parsed_val = val[1:-1]
            elif val.startswith("'") and val.endswith("'"):
                parsed_val = val[1:-1]
            else:
                try:
                    if "." in val:
                        parsed_val = float(val)
                    else:
                        parsed_val = int(val)
                except ValueError:
                    pass
            
            data[current_section][key] = parsed_val
            
    return Config(data)