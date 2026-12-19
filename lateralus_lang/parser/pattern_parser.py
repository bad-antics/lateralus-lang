# -*- coding: utf-8 -*-
"""
PatternParser for Lateralus Language.
Handles parsing of patterns for match expressions and destructuring.
"""

class PatternParser:
    def __init__(self, lexer):
        self.lexer = lexer
        self.current_token = self.lexer.next_token()

    def error(self, message):
        raise SyntaxError(f"Pattern parser error at token {self.current_token}: {message}")

    def eat(self, token_type):
        if self.current_token.type == token_type:
            self.current_token = self.lexer.next_token()
        else:
            self.error(f"Expected token type {token_type}, got {self.current_token.type}")

    def parse_pattern(self):
        """Parse a pattern, supporting ranges, literals, identifiers, and wildcards."""
        return self.parse_range_pattern()

    def parse_range_pattern(self):
        start_expr = self.parse_pattern_atom()

        # Check for range operator: '..' or '..<'
        if self.current_token.type in ('RANGE', 'RANGE_EXCLUSIVE', 'DOT_DOT', 'DOT_DOT_LT'):
            op = self.current_token.type
            self.eat(op)
            
            # Allow optional unary minus for negative upper bounds (e.g. -5..-1 or -5..<-1)
            is_negative = False
            if self.current_token.type == 'MINUS':
                is_negative = True
                self.eat('MINUS')

            end_expr = self.parse_pattern_atom()
            if is_negative:
                if hasattr(end_expr, 'value') and isinstance(end_expr.value, (int, float)):
                    end_expr.value = -end_expr.value
                else:
                    # If it's a node or name, wrap or negate appropriately
                    end_expr = NegatedPatternNode(end_expr)

            return RangePatternNode(start=start_expr, end=end_expr, exclusive=(op in ('RANGE_EXCLUSIVE', 'DOT_DOT_LT')))

        return start_expr

    def parse_pattern_atom(self):
        token = self.current_token
        if token.type == 'IDENT':
            self.eat('IDENT')
            return IdentifierPatternNode(name=token.value)
        elif token.type in ('INT', 'FLOAT'):
            self.eat(token.type)
            return LiteralPatternNode(value=token.value)
        elif token.type == 'MINUS':
            # Handle standalone negative number literal in pattern atom
            self.eat('MINUS')
            num_token = self.current_token
            if num_token.type in ('INT', 'FLOAT'):
                self.eat(num_token.type)
                return LiteralPatternNode(value=-num_token.value)
            else:
                self.error("Expected number after unary minus in pattern")
        elif token.type == 'UNDERSCORE':
            self.eat('UNDERSCORE')
            return WildcardPatternNode()
        else:
            self.error(f"Unexpected token in pattern: {token}")


class PatternNode:
    pass


class IdentifierPatternNode(PatternNode):
    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return f"IdentifierPattern({self.name})"


class LiteralPatternNode(PatternNode):
    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return f"LiteralPattern({self.value})"


class WildcardPatternNode(PatternNode):
    def __repr__(self):
        return "WildcardPattern(_)"


class NegatedPatternNode(PatternNode):
    def __init__(self, expr):
        self.expr = expr

    def __repr__(self):
        return f"NegatedPattern({self.expr})"


class RangePatternNode(PatternNode):
    def __init__(self, start, end, exclusive=False):
        self.start = start
        self.end = end
        self.exclusive = exclusive

    def __repr__(self):
        op = "..<" if self.exclusive else ".."
        return f"RangePattern({self.start} {op} {self.end})"