# Lychrel-candidate census — Python → Lateralus port

Recurring **$25 Python-port micro-bounty** (BOUNTIES.md → Recurring micro-bounties).
Claim issue: [#3465](https://github.com/bad-antics/lateralus-lang/issues/3465).

## What the program does

A number is a *Lychrel candidate* if repeatedly replacing it with the sum of
itself and its digit reversal never produces a palindrome within a fixed
number of steps. 196 is the smallest base-10 candidate.

The scan walks `1..99_999`, runs at most 25 reverse-and-add steps per number,
and stops as soon as the value palindromes. It prints the first ten candidates
and then the total count.

```
196
295
394
493
592
689
691
788
790
879
7256
```

## Files

| File | What it is |
|------|------------|
| `reference.py` | The Python 3 original (stdlib only, integer arithmetic). |
| `port.ltl` | The Lateralus port. Same algorithm, same output. |

## Reproduce

```sh
# Python original
python examples/ports/lychrel_census/reference.py

# Lateralus, interpreted (transpiled to Python)
python -m lateralus_lang run examples/ports/lychrel_census/port.ltl

# Lateralus → C99 → native binary
python -m lateralus_lang c examples/ports/lychrel_census/port.ltl -o /tmp/lychrel.c
gcc -O2 -std=c99 -o /tmp/lychrel /tmp/lychrel.c -lm
/tmp/lychrel
```

All three produce byte-identical output; `diff` on the three runs is empty.

## Port notes

- **Integer division.** Lateralus `/` is float division (`9 / 2` is `4.5`), so
  the digit shift is written `x = int(x / 10)`. `%` is already integer.
- **64-bit safety.** The 25-step limit is not arbitrary: the largest value
  reached anywhere in the `1..99_999` scan is `184_554_796_460_845_547`,
  comfortably inside a signed 64-bit integer. Raising the limit to 30 lets
  some candidates grow past `9_223_372_036_854_775_807`.
- **No strings.** Reversal is done arithmetically (`r = r * 10 + x % 10`), so
  the port never touches string helpers.

## Wall time

Windows 11, LLVM-MinGW `gcc -O2 -std=c99`, best of 7 runs (includes process
spawn for both):

| Backend | Wall time |
|---------|-----------|
| C99 binary (`lateralus c`) | ~31 ms |
| CPython 3.12 (`reference.py`) | ~2,425 ms |

~79× faster than the Python original.
