# -*- coding: utf-8 -*-
"""
Lateralus Linter
"""

import re
from typing import List, NamedTuple

class LintIssue(NamedTuple):
    rule: str
    message: str
    line: int
    column: int

class LintResult:
    def __init__(self, issues: List[LintIssue]):
        self.issues = issues

class LateralusLinter:
    def lint(self, source: str) -> LintResult:
        issues = []
        lines = source.splitlines()
        
        # We want to catch mutable default arguments in function definitions.
        # Function definitions can be `fn name(...)` or `pub fn name(...)`.
        # Parameters can be typed (`name: type = default`) or untyped (`name = default`).
        # Mutable defaults are typically collection literals like `[]`, `{}`, or `set()`.
        
        for line_idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            # Match function definitions starting with optional 'pub' followed by 'fn'
            if re.match(r'^(pub\s+)?fn\s+', stripped):
                # Extract parameter list inside parentheses
                start_paren = stripped.find('(')
                end_paren = stripped.rfind(')')
                if start_paren != -1 and end_paren != -1 and end_paren > start_paren:
                    params_str = stripped[start_paren + 1:end_paren]
                    if params_str.strip():
                        # Split parameters by comma, handling potential nesting if needed,
                        # but simple comma split works for standard signatures.
                        # Each parameter might look like: `items = []`, `items: list = []`, `items = none`
                        raw_params = [p.strip() for p in params_str.split(',')]
                        for param in raw_params:
                            if '=' in param:
                                parts = param.split('=', 1)
                                left_side = parts[0].strip()
                                default_val = parts[1].strip()
                                
                                # Parameter name is before the colon if typed, or the whole left side
                                if ':' in left_side:
                                    param_name = left_side.split(':', 1)[0].strip()
                                else:
                                    param_name = left_side
                                    
                                # Check if default value is mutable (e.g. [] or {})
                                if default_val in ('[]', '{}', 'list()', 'dict()', 'set()'):
                                    issues.append(LintIssue(
                                        rule="mutable-default",
                                        message=f"Parameter '{param_name}' has a mutable default value {default_val}",
                                        line=line_idx,
                                        column=1
                                    ))
                                    
        return LintResult(issues)