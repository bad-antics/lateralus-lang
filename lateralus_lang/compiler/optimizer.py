"""
Lateralus Language Compiler Optimizer
Handles AST optimizations, constant folding, and peep-hole rewrites.
"""

from typing import Any, Optional


class Optimizer:
    """Performs optimization passes on the Lateralus AST / Intermediate Representation."""

    def __init__(self, target_architecture: str = "x86_64"):
        self.target_architecture = target_architecture

    def optimize_multiplication(self, node: Any) -> Any:
        """
        Optimizes multiplication expressions. 
        Rewrites multiplications by powers of two into efficient left-shift operations (<<),
        ensuring type safety for integer operands and preventing invalid shifts on floats.
        """
        if getattr(node, "op", None) == "*":
            left = node.left
            right = node.right

            # Check if one of the operands is a power-of-two constant
            power_of_two, shift_amount = self._get_power_of_two(right)
            if power_of_two and self._is_integer_type(left):
                return self._create_shift_node(left, shift_amount)

            power_of_two, shift_amount = self._get_power_of_two(left)
            if power_of_two and self._is_integer_type(right):
                return self._create_shift_node(right, shift_amount)

        return node

    def _is_integer_type(self, node: Any) -> bool:
        """
        Determines whether an expression node evaluates to an integer type.
        Explicitly rejects floats and unknown types.
        """
        node_type = getattr(node, "inferred_type", None)
        
        # If type annotation is missing, inspect the literal value if present
        if node_type is None and hasattr(node, "value"):
            val = node.value
            if isinstance(val, int) and not isinstance(val, bool):
                return True
            if isinstance(val, float):
                return False
            return False

        if node_type in ("i8", "i16", "i32", "i64", "u8", "u16", "u32", "u64", "int", "uint"):
            return True
            
        # Floats and other types are strictly disallowed for bit shifts
        if node_type in ("f32", "f64", "float"):
            return False

        return False

    def _get_power_of_two(self, node: Any) -> tuple[bool, int]:
        """
        Checks if a node represents a constant power of two integer.
        Returns (is_power_of_two, shift_amount).
        """
        if not hasattr(node, "value"):
            return False, 0

        val = node.value
        # Ensure it's a pure integer (exclude floats or booleans)
        if not isinstance(val, int) or isinstance(val, bool):
            return False, 0

        if val > 0 and (val & (val - 1)) == 0:
            shift_amount = val.bit_length() - 1
            return True, shift_amount

        return False, 0

    def _create_shift_node(self, operand: Any, shift_amount: int) -> Any:
        """
        Constructs a bitwise left-shift AST node replacing the multiplication.
        """
        class ShiftNode:
            def __init__(self, left: Any, right: int, inferred_type: Any):
                self.op = "<<"
                self.left = left
                self.right = type('LiteralNode', (object,), {'value': right, 'inferred_type': 'i32'})()
                self.inferred_type = getattr(left, "inferred_type", "int")

            def __repr__(self) -> str:
                return f"({self.left} << {self.right.value})"

        return ShiftNode(operand, shift_amount, getattr(operand, "inferred_type", "int"))