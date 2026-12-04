# String Manipulation in Lateralus: stdlib/strings.ltl

## 1. Introduction

Almost every program touches text: normalising user input, parsing
key-value pairs, padding report columns, validating identifiers. Doing it
with ad-hoc loops is tedious and error-prone. `stdlib/strings.ltl`
provides nineteen small, pure functions covering the everyday cases —
case folding, whitespace trimming, substring search, split/join,
padding, and counting — so you can reach for them instead of writing
another `while` loop.

## 2. How the Module Is Organised

The functions fall into five groups:

- **Case & whitespace** — `upper`, `lower`, `trim`, `ltrim`, `rtrim`.
- **Predicates** — `contains`, `starts_with`, `ends_with`.
- **Rewriting** — `replace`, `split`, `join`, `repeat_str`.
- **Padding & formatting** — `pad_left`, `pad_right`, `format_int`.
- **Inspection** — `str_reverse`, `is_digits`, `index_of`, `count`.

Two implementation details are worth knowing:

- `replace` delegates to `str_replace`, which has **replace-all**
  semantics (like Python's `str.replace`): every non-overlapping
  occurrence is substituted, scanning left to right.
- `split` delegates to `str_split`. An **empty separator yields the
  list of characters** — this is exactly what `str_reverse` relies on
  internally.

## 3. The `stdlib/strings.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `upper` | `(s: str) -> str` | uppercased copy | ASCII case fold |
| `lower` | `(s: str) -> str` | lowercased copy | ASCII case fold |
| `trim` | `(s: str) -> str` | both ends stripped | whitespace both sides |
| `ltrim` | `(s: str) -> str` | left stripped | right side untouched |
| `rtrim` | `(s: str) -> str` | right stripped | left side untouched |
| `contains` | `(s: str, sub: str) -> bool` | substring test | |
| `starts_with` | `(s: str, prefix: str) -> bool` | prefix test | |
| `ends_with` | `(s: str, suffix: str) -> bool` | suffix test | |
| `replace` | `(s, old, new) -> str` | rewritten string | **all** occurrences |
| `split` | `(s: str, sep: str) -> list` | field list | `sep=""` → chars |
| `join` | `(parts: list, sep: str) -> str` | concatenation | inverse of `split` |
| `repeat_str` | `(s: str, n: int) -> str` | `s` × `n` | `n<=0` → `""` |
| `pad_left` | `(s, width, ch) -> str` | left-padded | never truncates |
| `pad_right` | `(s, width, ch) -> str` | right-padded | never truncates |
| `str_reverse` | `(s: str) -> str` | reversed string | char-wise |
| `is_digits` | `(s: str) -> bool` | all-ASCII-digits | `""` → `false` |
| `format_int` | `(n: int, width: int) -> str` | zero-padded int | `pad_left(to_str(n), w, "0")` |
| `index_of` | `(s: str, sub: str) -> int` | first index | `-1` when absent |
| `count` | `(s: str, sub: str) -> int` | occurrence count | non-overlapping |

## 4. Pinned Vectors

The test suite pins behaviours that are easy to get subtly wrong:

- `replace("aaa", "aa", "b")` → `"ba"` — the scan is non-overlapping,
  so the second `aa` never matches.
- `split("one::two:", ":")` → `["one", "", "two", ""]` — empty fields,
  including the trailing one, are preserved (Python `str.split`
  semantics).
- `pad_left("abc", 2, "0")` → `"abc"` — padding never truncates a
  string that already meets or exceeds `width`.
- `is_digits("")` → `false`, and `" 12"` / `"12 "` → `false` — only
  pure ASCII `0-9` content counts.
- `count("aaa", "aa")` → `1` — occurrences are counted
  non-overlapping, matching `str.count`.
- `format_int(42, 5)` → `"00042"`; `format_int(1234, 2)` → `"1234"`.

## 5. Runnable Example

`examples/strings_tutorial.ltl` exercises every function group with
printable output — run it with `lateralus run examples/strings_tutorial.ltl`.

## 6. Exercises

1. Write `slugify(s)` using `lower`, `replace`, and a filter over
   `split(s, "")` to keep only `a-z` and `-`.
2. Implement `count_words(s)` as `len(split(trim(s), " "))` and handle
   the empty-string case.
3. Build a fixed-width table printer: `pad_right(name, 20, " ")` +
   `pad_left(amount_str, 10, " ")`.
4. Use `index_of` + `slice` to extract the extension from a filename,
   returning `""` when `index_of(s, ".") == -1`.
