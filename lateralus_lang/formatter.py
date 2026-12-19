import re
from typing import List, Optional

class FormatConfig:
    def __init__(self, blank_lines_between_functions: int = 2):
        self.blank_lines_between_functions = blank_lines_between_functions

class LateralusFormatter:
    def __init__(self, config: Optional[FormatConfig] = None):
        self.config = config or FormatConfig()

    def format(self, source: str) -> str:
        lines = source.splitlines(keepends=True)
        lines = self._fix_blank_lines(lines)
        return "".join(lines)

    @staticmethod
    def _starts_block(stripped: str) -> bool:
        _block_starters = (
            "fn ", "enum ", "struct ", "impl ", "trait ",
            "pub fn ", "pub enum ", "pub struct ", "pub impl ", "pub trait "
        )
        return any(stripped.startswith(starter) for starter in _block_starters)

    def _fix_blank_lines(self, lines: list[str]) -> list[str]:
        """Ensure proper blank lines between functions and block declarations."""
        result = []
        prev_was_fn_end = False
        target_blanks = self.config.blank_lines_between_functions

        for line in lines:
            stripped = line.strip()
            if self._starts_block(stripped):
                if prev_was_fn_end:
                    # Insert requested number of blank lines
                    for _ in range(target_blanks):
                        result.append("\n")
                prev_was_fn_end = False
                result.append(line)
            else:
                if stripped == "" and result and result[-1].strip() == "":
                    # Let consecutive blanks be handled or collapsed later if needed,
                    # but for function spacing we explicitly manage it.
                    pass
                if not stripped:
                    prev_was_fn_end = True
                elif stripped.startswith("}"):
                    prev_was_fn_end = True
                else:
                    prev_was_fn_end = False
                result.append(line)

        return result