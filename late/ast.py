class VariableNode(Node):
    def __init__(self, name, value, range):
        self.name = name
        self.value = value
        self.range = range
        self.identifier_range = Range(
            start=Position(line=range.start.line, column=range.start.column + 3),
            end=Position(line=range.end.line, column=range.end.column - 1)
        )