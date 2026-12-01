def to_toml(self) -> str:
        """Serialize the manifest back to TOML format."""
        import json

        lines = []
        if self.name:
            lines.append(f'name = "{self.name}"')
        if self.version:
            lines.append(f'version = "{self.version}"')
        if self.description:
            lines.append(f'description = "{self.description}"')
        if self.authors:
            authors_json = json.dumps(self.authors)
            lines.append(f"authors = {authors_json}")

        if self.dependencies:
            lines.append("")
            lines.append("[dependencies]")
            for name, dep in sorted(self.dependencies.items()):
                if isinstance(dep, dict):
                    parts = []
                    if "version" in dep:
                        parts.append(f'version = "{dep["version"]}"')
                    if "path" in dep:
                        parts.append(f'path = "{dep["path"]}"')
                    lines.append(f"{name} = {{ {', '.join(parts)} }}")
                else:
                    lines.append(f'{name} = "{dep}"')

        if self.dev_dependencies:
            lines.append("")
            lines.append("[dev-dependencies]")
            for name, dep in sorted(self.dev_dependencies.items()):
                if isinstance(dep, dict):
                    parts = []
                    if "version" in dep:
                        parts.append(f'version = "{dep["version"]}"')
                    if "path" in dep:
                        parts.append(f'path = "{dep["path"]}"')
                    lines.append(f"{name} = {{ {', '.join(parts)} }}")
                else:
                    lines.append(f'{name} = "{dep}"')

        if self.scripts:
            lines.append("")
            lines.append("[scripts]")
            for name, cmd in sorted(self.scripts.items()):
                lines.append(f'{name} = "{cmd}"')

        return "\n".join(lines) + "\n"