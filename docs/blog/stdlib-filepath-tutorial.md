# Path Manipulation in Lateralus: stdlib/filepath.ltl

## 1. Introduction

Every program that touches the filesystem eventually needs to split a
path into directory and filename, swap an extension, or clean up a
user-supplied path before opening it. Doing that with `split`/`join` and
hand-rolled index arithmetic is where off-by-one bugs breed — trailing
slashes, hidden dotfiles, and `..` segments all have opinions.

`stdlib/filepath.ltl` packages the POSIX-flavoured subset of path
operations into nine small functions. This tutorial covers the API, the
edge cases the implementation actually has (they are pinned in the test
file), and a runnable example.

## 2. The `stdlib/filepath.ltl` API

### Splitting

| Function | Behaviour |
| :--- | :--- |
| `filepath_dirname(p)` | Everything before the last `/`; `"."` if none, `"/"` for root-level files |
| `filepath_basename(p)` | Everything after the last `/`; `""` for a trailing slash |
| `filepath_extension(p)` | From the **last** `.` in the basename, dot included; `""` if the dot is at index 0 or absent |
| `filepath_stem(p)` | Basename minus the extension; hidden files (`.gitignore`) are returned **unchanged** |

### Building

| Function | Behaviour |
| :--- | :--- |
| `filepath_join_path(parts)` | Joins with `/`, stripping trailing slashes from the accumulator and leading slashes from each part |
| `filepath_with_extension(p, ext)` | `stem + ext` in the same directory; `ext` is used verbatim (pass `".py"`, not `"py"`) |

### Normalizing

`filepath_normalize(p)` splits on `/`, drops `""` and `"."` segments,
resolves `".."` by popping the stack (or keeping a leading `..` for
relative paths), collapses duplicate slashes, and re-joins. Absolute
paths stay absolute; an empty result becomes `"."`.

### Queries

`filepath_is_absolute`, `filepath_is_relative`, `filepath_has_extension`
(case-sensitive).

## 3. Pinned Vectors and Edge Cases

`tests/stdlib_filepath_tutorial.ltl` pins ~30 expectations derived
directly from the module source. The interesting corners:

| Input | Result | Why |
| :--- | :--- | :--- |
| `dirname("/file.txt")` | `"/"` | last `/` at index 0 is special-cased |
| `dirname("/home/user/")` | `"/home/user"` | the **trailing** slash is the last one |
| `basename("/dir/")` | `""` | nothing follows the final slash |
| `extension(".gitignore")` | `""` | last dot at index 0 fails `idx > 0` |
| `stem(".gitignore")` | `".gitignore"` | same check — hidden files keep their name |
| `extension("archive.tar.gz")` | `".gz"` | last dot wins, not first |
| `extension("file.")` | `"."` | a trailing dot is still an extension |
| `normalize("a//b/./c")` | `"a/b/c"` | empty and `.` segments dropped |
| `normalize("../a")` | `"../a"` | leading `..` preserved for relative paths |
| `normalize("a/../b")` | `"b"` | `..` pops the previous segment |
| `normalize("")` | `"."` | empty path normalizes to dot |

## 4. Running the Example

`examples/filepath_tutorial.ltl` exercises all four groups on a realistic
path plus the quirky corners:

```shell
$ python -m lateralus_lang check examples/filepath_tutorial.ltl
✓ examples/filepath_tutorial.ltl: OK
$ python -m lateralus_lang check tests/stdlib_filepath_tutorial.ltl
✓ tests/stdlib_filepath_tutorial.ltl: OK
```

## 5. Going Further

- Always `normalize` user-supplied paths before prefix checks —
  `"/safe/../etc/passwd"` starts with `/safe` but resolves elsewhere.
- `is_absolute` only checks the leading `/`; on Windows-style inputs
  (`C:\\...`) it returns false — this module is POSIX-only by design.
- `with_extension` does not validate `ext`; a missing dot produces
  `filepy`. Keep the dot in your constant.
