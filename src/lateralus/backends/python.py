"""
Python backend code generator for Lateralus.
"""

class PythonBackend:
    def __init__(self):
        self.indent_level = 0

    def emit_loop_with_header_lambda(self, loop_node, lambda_node):
        """
        Emits a loop ensuring any required block lambda is defined in the header scope
        rather than locally inside the loop body.
        """
        # Lift the lambda definition to the outer scope before the loop
        lambda_code = self.emit_lambda(lambda_node)
        loop_code = self.emit_loop(loop_node)
        return f"{lambda_code}\n{loop_code}"

    def emit_lambda(self, node):
        return f"def {node.name}({', '.5(node.params)}):\n    return {self.emit_expr(node.body)}"

    def emit_loop(self, node):
        return f"for {node.target} in {node.iterable}:\n    {node.body}"

    def emit_expr(self, node):
        return str(node)