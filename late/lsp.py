def get_definition(self, position):
    for node in self.ast.walk():
        if node.type == "variable" and node.range.start <= position <= node.range.end:
            return {
                "uri": self.file_path,
                "range": {
                    "start": {"line": node.range.start.line, "character": node.range.start.column},
                    "end": {"line": node.range.end.line, "character": node.range.end.column},
                },
            }
    return None