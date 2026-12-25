import copy

class ConfigSchema:
    def __init__(self):
        self.sections = {}

    def section(self, name):
        if name not in self.sections:
            self.sections[name] = ConfigSectionSchema(name)
        return self.sections[name]

    def apply_defaults(self, data):
        for section_name, section_schema in self.sections.items():
            if section_name not in data:
                data[section_name] = {}
            for field_name, field_schema in section_schema.fields.items():
                if field_name not in data[section_name]:
                    if field_schema.default is not None:
                        data[section_name][field_name] = copy.deepcopy(field_schema.default)


class ConfigSectionSchema:
    def __init__(self, name):
        self.name = name
        self.fields = {}

    def field(self, name, type_name, default=None):
        self.fields[name] = ConfigFieldSchema(name, type_name, default)
        return self


class ConfigFieldSchema:
    def __init__(self, name, type_name, default=None):
        self.name = name
        self.type_name = type_name
        self.default = default


def parse_config(raw_input, schema):
    # Basic mock parser for configuration string/data structures depending on context
    # If raw_input is a string like "[export]", we parse sections.
    data = {}
    current_section = None
    
    if isinstance(raw_input, str):
        for line in raw_input.splitlines():
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                current_section = line[1:-1]
                if current_section not in data:
                    data[current_section] = {}
            elif "=" in line and current_section:
                key, val = line.split("=", 1)
                data[current_section][key.strip()] = val.strip()
    elif isinstance(raw_input, dict):
        data = copy.deepcopy(raw_input)

    schema.apply_defaults(data)
    
    return ConfigResult(data)


class ConfigResult:
    def __init__(self, data):
        for section_name, section_dict in data.items():
            setattr(self, section_name, ConfigNamespace(section_dict))


class ConfigNamespace:
    def __init__(self, d):
        for k, v in d.items():
            if isinstance(v, dict):
                setattr(self, k, ConfigNamespace(v))
            else:
                setattr(self, k, v)