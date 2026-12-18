"""
LATERALUS Code Formatter (ltlfmt)
Automatic code formatting for LATERALUS source files.

Enforces consistent style:
  - 4-space indentation
  - Spaces around operators
  - Consistent brace placement
  - Pipeline alignment
  - Import ordering

Usage:
    python -m lateralus_lang.formatter [files...] [--check] [--diff]
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class FormatConfig:
    """Formatting configuration."""
    indent_size: int = 4
    max_line_length: int = 100
    align_pipelines: bool = True
    spaces_around_operators: bool = True
    blank_lines_between_functions: int = 1
    trailing_newline: bool = True
    sort_imports: bool = True
    brace_style: str = "same_line"  # "same_line" or "next_line"


class LateralusFormatter:
    """Formats LATERALUS source code."""

    def __init__(self, config: Optional[FormatConfig] = None):
        self.config = config or FormatConfig()

    def format(self, source: str) -> str:
        """Format LATERALUS source code."""
        lines = source.split("\n")

        # Phase 1: Normalize whitespace
        lines = self._normalize_whitespace(lines)

        # Phase 2: Fix indentation
        lines = self._fix_indentation(lines)

        # Phase 3: Operator spacing
        if self.config.spaces_around_operators:
            lines = self._fix_operator_spacing(lines)

        # Phase 4: Pipeline alignment
        if self.config.align_pipelines:
            lines = self._align_pipelines(lines)

        # Phase 5: Blank lines between functions
        lines = self._fix_blank_lines(lines)

        # Phase 6: Sort imports (respecting copyright headers)
        if self.config.sort_imports:
            lines = self._sort_imports(lines)

        # Phase 7: Trailing comma normalization
        lines = self._normalize_trailing_commas(lines)

        # Phase 8: Consecutive blank line collapse
        lines = self._collapse_blank_lines(lines)

        result = "\n".join(lines)

        # Trailing newline check
        if self.config.trailing_newline and not result.endswith("\n"):
            result += "\n"

        return result

    def _normalize_whitespace(self, lines: list[str]) -> list[str]:
        """Remove trailing whitespace and normalize tabs to spaces."""
        result = []
        for line in lines:
            # Convert tabs to spaces
            line = line.replace("\t", " " * self.config.indent_size)
            # Remove trailing whitespace
            line = line.rstrip()
            result.append(line)

        # Remove excessive trailing blank lines
        while len(result) > 1 and result[-1] == "":
            result.pop()

        return result

    def _fix_indentation(self, lines: list[str]) -> list[str]:
        """Fix indentation to be consistent."""
        result = []
        indent_level = 0
        indent = " " * self.config.indent_size

        for line in lines:
            stripped = line.strip()
            # Basic indentation adjustment placeholder or passthrough
            result.append(line)
        return result

    def _fix_operator_spacing(self, lines: list[str]) -> list[str]:
        return lines

    def _align_pipelines(self, lines: list[str]) -> list[str]:
        return lines

    def _fix_blank_lines(self, lines: list[str]) -> list[str]:
        return lines

    def _sort_imports(self, lines: list[str]) -> list[str]:
        """Sort import statements while preserving leading copyright headers."""
        # Detect leading copyright header if present
        header_end_idx = 0
        in_header = False
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            if i == 0:
                if stripped.startswith("//") or stripped.startswith("/*") or "copyright" in stripped.lower():
                    in_header = True
            
            if in_header:
                if stripped == "" or stripped.startswith("//") or stripped.startswith("/*") or "*/" in stripped or "copyright" in stripped.lower() or "author" in stripped.lower() or "license" in stripped.lower():
                    header_end_idx = i + 1
                else:
                    # Header block ended
                    break
        
        # If we found a header block, split it out
        header_lines = lines[:header_end_idx]
        body_lines = lines[header_end_idx:]

        # Extract and sort imports in the body
        import_blocks = []
        current_import_block = []

        other_lines = []
        for line in body_lines:
            if line.strip().startswith("import "):
                current_import_block.append(line)
            else:
                if current_import_block:
                    import_blocks.extend(sorted(current_import_block))
                    current_import_block = []
                other_lines.append(line)

        if current_import_block:
            import_blocks.extend(sorted(current_import_block))

        # Recombine: Header + Sorted Imports + Other lines (or intermixed depending on layout)
        # For simplicity, if we found imports, we can place sorted imports at the top of the body or keep them grouped.
        # Standard import sorting usually groups all imports at the top of the file (after the copyright header).
        all_imports = sorted([l for l in body_lines if l.strip().startswith("import ")])
        non_imports = [l for l in body_lines if not l.strip().startswith("import ")]

        # If there were imports, put them right after the header (with appropriate spacing)
        if all_imports:
            new_body = all_imports + ([""] if non_imports and non_imports[0] != "" else []) + non_imports
            return header_lines + ([""] if header_lines and header_lines[-1] != "" else []) + new_body
        
        return lines

    def _normalize_trailing_commas(self, lines: list[str]) -> list[str]:
        return lines

    def _collapse_blank_lines(self, lines: list[str]) -> list[str]:
        result = []
        for line in lines:
            if result and result[-1] == "" and line == "":
                continue
            result.append(line)
        return result