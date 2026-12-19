# I/O & Path Helpers in Lateralus: stdlib/io.ltl

## 1. Introduction

`stdlib/io.ltl` covers console prompts, host file operations, and
small string/path helpers. The deterministic helpers
(`split_lines`, `basename`, `path_join`) are fully testable in pure
Lateralus; the file ops delegate to host primitives at runtime.

## 2. The `stdlib/io.ltl` API

| Group | Functions |
|---|---|
| Console | `read_line`, `prompt`, `read_int`, `read_float`, `print_table` |
| Files | `read_file`, `write_file`, `append_file`, `file_exists`, `lines_of` |
| Strings | `split_lines` |
| Paths | `basename`, `dirname`, `path_join`, `extension` |

## 3. Pinned Edge-Case Vectors (deterministic helpers)

- **`split_lines(s)`** splits on `\n` only:
  - `"a\nb\nc"` → `["a","b","c"]`; `""` → `[]`; `"x"` → `["x"]`
  - Interior blanks preserved: `"a\n\nb"` → `["a","","b"]`
  - Trailing newline adds **no** extra element: `"a\n"` → `["a"]`;
    `"a\n\n"` → `["a",""]`
- **`basename(path)`** treats **both `/` and `\`** as separators:
  - `"/a/b/c.txt"` → `"c.txt"`, `"a\\b\\c"` → `"c"`
  - `"/only/dir/"` → `""` (trailing separator), `"/"` → `""`
- **`path_join(base, name)`** avoids double separators:
  - `path_join("/a/b/", "c")` → `"/a/b/c"`; `path_join("", "c")` → `"c"`
  - `path_join("C:\\dir", "f")` → `"C:\\dir/f"` (mixed seps preserved)

## 4. Known Limitations (honest documentation)

- **`dirname(path)`** is incomplete — it computes the last-separator
  index but returns the **unsliced input path** (or `"."` when no
  separator exists). Pinned: `dirname("/a/b/c.txt")` → `"/a/b/c.txt"`.
- **`extension(path)`** likewise returns the **basename**, not the
  dot-suffix: `extension("dir/f.txt")` → `"f.txt"`.
- File ops (`read_file`, `write_file`, `append_file`, `file_exists`,
  `lines_of`, `read_line`, `prompt`, `read_int`, `read_float`,
  `print_table`) resolve to host primitives — behavior depends on
  the runtime target, so they are documented but not unit-pinned.

## 5. Runnable Example

`examples/io_tutorial.ltl` splits lines, extracts basenames, joins
paths, and prints the actual (quirky) `dirname`/`extension`
outputs — run with `lateralus run examples/io_tutorial.ltl`.

## 6. Exercises

1. Implement a correct `dirname` via slice on the last separator.
2. Implement `extension` returning `".txt"`-style suffix or `""`.
3. Write `is_absolute(path)` handling `/`, `\\`, and drive letters.
4. Add `normalize(path)` collapsing `.`/`..`/duplicate separators.
