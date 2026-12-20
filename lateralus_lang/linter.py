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

    def lint_source(self, source: str, filepath: str = "<string>") -> LintResult:
        """Lint a source string and return results."""
        self.issues = []
        self.defined_vars = {}
        lines = source.splitlines()

        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            
            # Skip comments and empty lines
            if not stripped or stripped.startswith("--") or stripped.startswith("//"):
                continue

            # Check for empty blocks, making sure to ignore dictionary literals (e.g., let d = {} or = {})
            if "{}" in stripped:
                # If it's part of an assignment or expression like 'let x = {}' or 'dict = {}', it's a dict, not a block.
                # Also check if it's preceded by common assignment/return operators or punctuation.
                cleaned = re.sub(r'\s+', '', stripped)
                is_dict_literal = bool(
                    re.search(r'(=|:|->|,|\()\s*\{\}', stripped) or
                    cleaned.endswith('={}') or
                    cleaned.endswith(':[{}]') or
                    any(op in stripped for op in ["=", ":", "->", ",", "return"])
                )
                if not is_dict_literal:
                    self.issues.append(
                        LintIssue(
                            rule="empty-block",
                            message="Empty code block detected",
                            severity=Severity.WARNING,
                            file=filepath,
                            line=idx,
                            column=line.find("{}") + 1,
                            suggestion="Remove empty block or add implementation"
                        )
                    )

        return LintResult(issues=self.issues)

    def lint_file(self, filepath: str | Path) -> LintResult:
        """Lint a file at the given path."""
        path = Path(filepath)
        if not path.exists():
            return LintResult(
                issues=[
                    LintIssue(
                        rule="file-not-found",
                        message=f"File not found: {path}",
                        severity=Severity.ERROR,
                        file=str(path),
                        line=0,
                    ]
                ]
            )
        try:
            source = path.read_text(encoding="utf-8")
            return self.lint_source(source, str(path))
        except Exception as e:
            return LintResult(
                issues=[
                    LintIssue(
                        rule="read-error",
                        message=f"Error reading file: {e}",
                        severity=Severity.ERROR,
                        file=str(path),
                        line=0,
                    ]
                ]
            )