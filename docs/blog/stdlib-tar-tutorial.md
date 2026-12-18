# Tar Headers in Lateralus

`stdlib/tar.ltl` builds POSIX ustar archives byte by byte: `write_entry`
lays down the512-byte header (name@0, octal mode@100, size@124,
checksum@148, `ustar` magic@257) and pads the payload to the block size.

## The fixed vectors

```lateralus
let entry = {}
entry["name"] = "a.txt"
entry["bytes"] = [65]                 // "A"
let rec = write_entry(entry)
assert len(rec) == 1024               //512 header +1 byte +511 pad
assert rec[0] == 97                   // 'a'
assert rec[156] == 48                 // typeflag '0' = regular file
assert block_size() == 512
```

The **checksum** is the classic tar gotcha: sum all header bytes
(fields148–155 pre-filled with spaces), write it as7 octal digits, then
force byte155 to space (NUL-terminated field). All pinned in
`tests/stdlib_tar_tutorial.ltl` (inline-mirror per #260; ASCII-only
`bytes_of` replacement via `ord`).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_tar_tutorial.ltl
python -m lateralus_lang run examples/tar_tutorial.ltl
```
