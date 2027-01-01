# Roman numeral port

This example ports a small canonical Roman-numeral encoder and decoder from
Python to Lateralus. It uses subtractive notation, rejects non-canonical forms,
and checks every value from 1 through 3999.

Run both references from the repository root.

```powershell
python examples/ports/roman_numerals/reference.py
python -m lateralus_lang run examples/ports/roman_numerals/roman_numerals.ltl
```

Compile the Lateralus program to a native binary.

```powershell
python -m lateralus_lang c examples/ports/roman_numerals/roman_numerals.ltl -o roman_numerals.c
```
