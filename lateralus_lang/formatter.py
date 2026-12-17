import re

class LateralusFormatter:
    def format(self, code: str) -> str:
        lines = code.splitlines()
        formatted_lines = []
        indent_level = 0
        
        for line in lines:
            stripped = line.strip()
            if not stripped:
                formatted_lines.append("")
                continue
                
            # Count structural braces while ignoring strings and comments
            net_braces = self._count_structural_braces(stripped)
            
            if net_braces < 0:
                indent_level = max(0, indent_level + net_braces)
                
            formatted_lines.append("    " * indent_level + stripped)
            
            if net_braces > 0:
                indent_level += net_braces
                
        return "\n".join(formatted_lines) + ("\n" if code.endswith("\n") else "")

    def _count_structural_braces(self, line: str) -> int:
        """Counts net opening minus closing braces outside of string literals."""
        in_string = None
        escape = False
        net = 0
        i = 0
        while i < len(line):
            char = line[i]
            if escape:
                escape = False
                i += 1
                continue
            if char == '\\' and in_string is not None:
                escape = True
                i += 1
                continue
            if in_string is not None:
                if char == in_string:
                    in_string = None
                i += 1
                continue
            
            if char in ('"', "'"):
                in_string = char
            elif char == '{':
                net += 1
            elif char == '}':
                net -= 1
            i += 1
        return net