#!/usr/bin/env python3
"""
Logfmt parser implementation for Lateralus standard library.
Parses key=value pairs adhering to logfmt specifications:
- Supports bare, double-quoted (with \", \\, \n, \t, etc.), and empty values.
- Rejects malformed input (missing =, unterminated quote, stray text) with nonzero exit and byte offset.
- Last duplicate key wins.
"""

import sys

def parse_logfmt(line: str):
    """
    Parses a single logfmt line.
    Returns a dict of key-value pairs if successful.
    Raises ValueError(offset) if malformed.
    """
    n = len(line)
    i = 0
    result = {}

    while i < n:
        # Skip leading whitespace
        while i < n and line[i].isspace():
            i += 1
        if i >= n:
            break

        # Check for stray text or invalid characters before key
        # Keys start with non-whitespace, non-= characters
        key_start = i
        while i < n and not line[i].isspace() and line[i] != '=':
            i += 1
        
        if i == key_start:
            raise ValueError(f"stray text or empty key at offset {i}")
        
        key = line[key_start:i]

        # Skip whitespace around '='
        while i < n and line[i].isspace():
            i += 1

        if i >= n or line[i] != '=':
            raise ValueError(f"missing '=' for key '{key}' at offset {i}")
        
        # Consume '='
        i += 1

        # Skip whitespace around value
        while i < n and line[i].isspace():
            # Wait, logfmt spec usually allows space after '=' only if quoted or bare.
            # Actually, standard logfmt: key=value, key="value". Spaces separate pairs, not key = value.
            break

        if i < n and line[i] == '"':
            # Quoted value
            i += 1 # consume opening quote
            val_chars = []
            escaped = False
            unterminated = True
            val_start_offset = i - 1

            while i < n:
                ch = line[i]
                if escaped:
                    if ch == 'n':
                        val_chars.append('\n')
                    elif ch == 't':
                        val_chars.append('\t')
                    elif ch == 'r':
                        val_chars.append('\r')
                    elif ch == '"':
                        val_chars.append('"')
                    elif ch == '\\':
                        val_chars.append('\\')
                    else:
                        val_chars.append(ch)
                    escaped = False
                elif ch == '\\':
                    escaped = True
                elif ch == '"':
                    unterminated = False
                    i += 1
                    break
                else:
                    val_chars.append(ch)
                i += 1

            if unterminated:
                raise ValueError(f"unterminated quote for key '{key}' at offset {val_start_offset}")
            
            value = "".join(val_chars)
            result[key] = value

        else:
            # Bare value (up to next whitespace)
            val_start = i
            while i < n and not line[i].isspace():
                i += 1
            value = line[val_start:i]
            # Empty value is valid (e.g., key= or key="")
            result[key] = value

        # After a value, we expect whitespace or end of line.
        # If there's non-whitespace immediately following without a space, it's malformed stray text.
        if i < n and not line[i].isspace():
            raise ValueError(f"stray text after value at offset {i}")

    return result

def main():
    if len(sys.argv) < 2:
        # Read from stdin if no file/arg provided
        data = sys.stdin.read()
    else:
        data = " ".join(sys.argv[1:])

    try:
        parsed = parse_logfmt(data)
        for k, v in parsed.items():
            print(f"{k}={v}")
        sys.exit(0)
    except ValueError as e:
        # Extract offset if present in message
        sys.stderr.write(f"Error: {e}\n")
        sys.exit(1)

if __name__ == "__main__":
    main()