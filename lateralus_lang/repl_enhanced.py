"""
Enhanced REPL implementation for Lateralus.
Provides colorized output, syntax assistance, multiline continuation, and autocomplete.
"""

import sys
import os

try:
    import readline
except ImportError:
    readline = None


class REPLSession:
    """Manages an enhanced interactive REPL session for Lateralus."""

    def __init__(self, color: bool = True):
        self.color = color
        self.history = []
        self.variables = {}
        self._setup_readline()

    def _setup_readline(self):
        if readline is not None:
            # Setup tab completion if possible
            readline.parse_and_bind("tab: complete")
            readline.set_completer(self._completer)

    def _completer(self, text: str, state: int):
        options = [v for v in self.variables.keys() if v.startswith(text)]
        # Add basic language keywords
        keywords = ["fn", "let", "mut", "if", "else", "match", "struct", "enum", "trait", "impl", "use", "pub"]
        options.extend([k for k in keywords if k.startswith(text)])
        if state < len(options):
            return options[state]
        else:
            return None

    def needs_continuation(self, code: str) -> bool:
        """Determine if the code block requires continuation lines.
        
        Checks for unmatched opening braces, parentheses, and brackets,
        while correctly ignoring any occurrences inside string literals.
        """
        in_string = False
        escape = False
        
        counts = {
            "{": 0, "}": 0,
            "(": 0, ")": 0,
            "[": 0, "]": 0
        }
        
        i = 0
        while i < len(code):
            char = code[i]
            
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
            else:
                if char == '"':
                    in_string = True
                elif char in counts:
                    counts[char] += 1
            i += 1
            
        # If we ended while still inside a string literal, we definitely need continuation
        if in_string:
            return True

        open_braces = counts["{"] - counts["}"]
        open_parens = counts["("] - counts[")"]
        open_brackets = counts["["] - counts["]"]

        return (open_braces > 0) or (open_parens > 0) or (open_brackets > 0)

    def run(self):
        """Run the interactive REPL session."""
        print("Lateralus Enhanced REPL v3.0")
        print("Type 'exit' or press Ctrl+D to quit. Type 'help' for assistance.")
        
        buffer = []
        while True:
            prompt = "... " if buffer else ">>> "
            try:
                line = input(prompt)
            except (KeyboardInterrupt, EOFError):
                print("\nExiting...")
                break

            if not buffer and line.strip() == "exit":
                break
            if not line.strip() and not buffer:
                continue

            buffer.append(line)
            full_code = "\n".join(buffer)

            if self.needs_continuation(full_code):
                continue

            # Reset buffer for next statement
            buffer = []
            self.history.append(full_code)
            
            # Simple evaluation mock / execution
            self._evaluate(full_code)

    def _evaluate(self, code: str):
        """Evaluate a complete code statement."""
        code_str = code.strip()
        if code_str.startswith("let "):
            parts = code_str[4:].split("=", 1)
            if len(parts) == 2:
                var_name = parts[0].strip()
                var_val = parts[1].strip()
                self.variables[var_name] = var_val
                if self.color:
                    print(f"\033[32m{var_name} = {var_val}\033[0m")
                else:
                    print(f"{var_name} = {var_val}")
                return

        # Default echo/eval display
        if self.color:
            print(f"\033[36m=> {code_str}\033[0m")
        else:
            print(f"=> {code_str}")