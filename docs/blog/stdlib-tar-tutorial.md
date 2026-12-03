# TAR Archives in Lateralus: stdlib/tar.ltl

## 1. Introduction

`stdlib/tar.ltl` reads and writes **ustar** archives entirely in
pure Lateralus — archives are plain lists of byte values (ints).
It implements the 512-byte header block, octal numeric fields,
NUL-terminated strings, per-entry data padding, and the standard
two-block zero terminator.

## 2. The `stdlib/tar.ltl` API

| Group | Functions |
|---|---|
| Constants | `block_size` (512), `type_regular` `"0"`, `type_link` `"1"`, `type_symlink` `"2"`, `type_dir` `"5"` |
| Archive | `read(archive)`, `write(entries)` |
| Entry | `write_entry(e)` |
| Helpers | `make_zeros`, `all_zero`, `cstr`, `bytes_to_str`, `octal`, `put_str`, `put_oct` |

## 3. Wire Format (pinned)

- Header = 512 bytes: name[0:100], mode[100:108], uid[108:116],
  gid[116:124], size[124:136], mtime[136:148], chksum[148:156],
  typeflag[156], linkname[157:257], magic `"ustar"`@257, version
  `"00"`@263.
- Numeric fields are **octal ASCII, NUL/space padded** —
  `put_oct` writes `itoa_base(v,8)` left-padded to `n-1` + trailing
  space; `octal` reads only chars `0`–`7`.
- File data follows the header, padded with zeros to a 512-byte
  boundary. `write()` appends **1024 zero bytes** (two blocks).
- `read()` stops at the first all-zero header block.

## 4. Pinned Edge-Case Vectors

- `write([entry("f.txt",[104,105])])` → `512 + 512 + 1024` bytes
  (2-byte payload still occupies a full data block).
- Empty payload (`bytes: []`) → header only + tail.
- Roundtrip preserves `name`, `bytes`, `size`, `mode`, `mtime`,
  `type`; `uid`/`gid` read back as `0` (write hardcodes them).
- `read` returns entries in archive order; `prefix`@345 is joined
  as `prefix + "/" + name` when non-empty.
- `cstr` stops at the first NUL; `octal` ignores non-octal bytes.
- `all_zero([])` → `true` (vacuous).

## 5. Runnable Example

`examples/tar_tutorial.ltl` builds a file + directory entry,
serializes, parses back, and prints metadata — run with
`lateralus run examples/tar_tutorial.ltl`.

## 6. Exercises

1. Add `extract(archive, dest_map)` writing `bytes` per entry.
2. Implement GNU long-name (`'L'` typeflag) support for names >100.
3. Write `list(archive)` producing `ls -l`-style output.
4. Add `append(entries, new)` merging archives correctly.
