"""
LATERALUS Linter (ltllint)
Static analysis and code quality checks for LATERALUS source files.

Checks:
  - Unused variables
  - Undefined references
  - Style violations
  - Potential bugs
  - Complexity warnings

Usage:
    python -m lateralus_lang.linter [files...] [--strict] [--fix]
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional


class Severity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    HINT = "hint"


@dataclass
class LintIssue:
    """A single lint issue."""
    rule: str
    message: str
    severity: Severity
    file: str
    line: int
    column: int = 0
    suggestion: Optional[str] = None

    def __str__(self):
        sev = self.severity.value.upper()
        loc = f"{self.file}:{self.line}"
        if self.column > 0:
            loc += f":{self.column}"
        s = f"  {sev:7} {loc:30} [{self.rule}] {self.message}"
        if self.suggestion:
            s += f"\n           suggestion: {self.suggestion}"
        return s


@dataclass
class LintResult:
    """Result of linting a file or project."""
    issues: list[LintIssue] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.ERROR)

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.WARNING)

    @property
    def has_errors(self) -> bool:
        return self.error_count > 0


# --- Lint Rules --------------------------------------------------------

LATERALUS_BUILTINS = {
    "println", "print", "len", "str", "int", "float", "type", "range",
    "map", "filter", "reduce", "sort", "reverse", "zip", "enumerate",
    "sum", "min", "max", "abs", "sqrt", "keys", "values", "split",
    "join", "contains", "append", "pop", "slice", "upper", "lower",
    "trim", "replace", "starts_with", "ends_with", "repr", "char_at",
    "dict_get", "assert_eq", "hash_sha256", "hash_blake2b",
    "random_token", "base64_encode", "base64_decode", "hex_encode",
    "hex_decode", "hmac_sign", "hmac_verify", "input", "round",
    "floor", "ceil", "log", "sin", "cos", "tan", "repeat",
}

LATERALUS_KEYWORDS = {
    "fn", "let", "const", "if", "else", "for", "while", "return",
    "match", "struct", "interface", "import", "from", "as", "in",
    "throw", "try", "catch", "emit", "probe", "measure", "pass",
    "break", "continue", "and", "or", "not", "true", "false", "none",
    # v1.3+ keywords
    "async", "await", "yield", "spawn", "foreign",
    # v1.5+ keywords
    "enum", "trait", "impl", "pub", "type", "where", "self",
}


class LateralusLinter:
    """Static analysis for LATERALUS source code."""

    def __init__(self, strict: bool = False):
        self.strict = strict
        self.issues: list[LintIssue] = []
        self.defined_vars: dict[str, int] = {}  # name -> line

    def lint_source(self, source: str, filename: str = "<string>") -> LintResult:
        self.issues = []
        self.defined_vars = {}
        lines = source.splitlines()

        for line_idx, line in enumerate(lines, 1):
            self._check_line(line, line_idx, filename)

        return LintResult(issues=list(self.issues))

    def _check_line(self, line: str, line_no: int, filename: str):
        # Check for trailing whitespace
        if line.endswith(" ") or line.endswith("\t"):
            self.issues.append(
                LintIssue(
                    rule="E001",
                    message="Trailing whitespace detected",
                    severity=Severity.WARNING if not self.strict else Severity.ERROR,
                    file=filename,
                    line=line_no,
                    column=len(line),
                    suggestion="Remove trailing whitespace",
                )
            )

        # Check variable declarations using [ \t]+ for spacing consistency after keywords
        let_match = re.match(r"^\s*(?:let|const|var)[ \t]+([a-zA-Z_][a-zA-Z0-9_]*)", line)
        if let_match:
            var_name = let_match.group(1)
            self.defined_vars[var_name] = line_no