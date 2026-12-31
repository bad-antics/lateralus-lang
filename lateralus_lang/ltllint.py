"""
Lateralus Language Linter (ltllint)
"""

import re
from typing import List, Dict, Any, Tuple


class LinterWarning:
    def __init__(self, line: int, col: int, message: str, code: str):
        self.line = line
        self.col = col
        self.message = message
        self.code = code

    def __repr__(self) -> str:
        return f"[{self.code}] line {self.line}:{self.col} - {self.message}"


def lint_source(source_code: str) -> List[LinterWarning]:
    warnings: List[LinterWarning] = []
    lines = source_code.splitlines()

    # Regex patterns
    mut_binding_pattern = re.compile(r'\blet\s+mut\s+([a-zA-Z_][a-zA-Z0-9_]*)')
    mut_keyword_usage = re.compile(r'\bmut\b')

    for line_idx, line in enumerate(lines, start=1):
        # Check for 'mut' keyword suggestions or standalone/misused 'mut'
        for match in mut_keyword_usage.finditer(line):
            col = match.start() + 1
            # If 'mut' is used outside of 'let mut', suggest checking keyword usage or renaming
            prefix = line[:match.start()].strip()
            if not prefix.endswith('let') and 'let mut' not in line:
                warnings.append(LinterWarning(
                    line=line_idx,
                    col=col,
                    message="Consider reviewing 'mut' keyword usage; variable mutability in Lateralus is handled via standard bindings or explicit modifiers.",
                    code="LT001"
                ))

        # Check for mutable bindings and unused variables
        for match in mut_binding_pattern.finditer(line):
            var_name = match.group(1)
            col = match.start() + 1

            # Check if the variable is used anywhere else in the source code
            # We look for occurrences of var_name as an identifier after this line or elsewhere
            is_used = False
            for other_idx, other_line in enumerate(lines, start=1):
                if other_idx == line_idx:
                    # Check usage after the declaration on the same line
                    remainder = other_line[match.end():]
                    if re.search(rf'\b{var_name}\b', remainder):
                        is_used = True
                        break
                else:
                    if re.search(rf'\b{var_name}\b', other_line):
                        is_used = True
                        break

            if not is_used:
                warnings.append(LinterWarning(
                    line=line_idx,
                    col=col,
                    message=f"Unused mutable binding '{var_name}'. Consider removing 'mut' or using the variable.",
                    code="LT002"
                ))

    return warnings