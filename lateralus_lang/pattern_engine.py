import re
from typing import Any, List, Optional, Union

# ... [existing code up to PatternParser._parse_regex] ...

    def _parse_regex(self) -> Any:
        """Parse a regex pattern literal, e.g., /foo/i."""
        # We are at the opening '/'
        self._advance()  # consume '/'
        buf: List[str] = []
        escaped = False
        while not self._is_at_end():
            ch = self._peek()
            if escaped:
                buf.append(ch)
                escaped = False
                self._advance()
            elif ch == '\\':
                escaped = True
                buf.append(ch)
                self._advance()
            elif ch == '/':
                self._advance()  # consume closing '/'
                break
            else:
                buf.append(ch)
                self._advance()

        # Parse optional flags following the closing '/'
        flags_str = ""
        while not self._is_at_end() and self._peek().isalpha():
            flags_str += self._advance()

        re_flags = 0
        for f in flags_str:
            if f == 'i':
                re_flags |= re.IGNORECASE
            elif f == 'm':
                re_flags |= re.MULTILINE
            elif f == 's':
                re_flags |= re.DOTALL
            elif f == 'x':
                re_flags |= re.VERBOSE

        pat_str = "".join(buf)
        if re_flags:
            return Pattern.regex_pat(pat_str, flags=re_flags)
        return Pattern.regex_pat(pat_str)

# ... [rest of the file remains unchanged] ...