# MIME Detection in Lateralus

`stdlib/mime.ltl` implements MIME type detection: file-extension mapping,
magic-byte sniffing, and content-type header generation. The module keeps the
API small — `getMediaType`, `isMimeType`, `getContentType`, and
`isMimeTypeExtension` — backed by an internal lookup table.

## Extension mapping

`getMediaType` is an O(1) hash-table lookup from file extension to a
`ContentType` (media type plus parameters). Unknown extensions return none:

```lateralus
// png -> image/png, jpg -> image/jpeg, txt -> text/plain, xyz -> none
let t = getMediaType("png")
assert t != null
assert getMediaType("xyz") == null
```

The pinned vectors live in `tests/stdlib_mime_tutorial.ltl`:

```lateralus
assert mime_type_of("png") == "image/png"
assert mime_type_of("jpg") == "image/jpeg"
assert mime_type_of("xyz") == ""
```

## Magic-byte sniffing

`isMimeType` checks whether a byte slice starts with the known magic bytes
for a media type — `0xFF 0xD8 0xFF` for JPEG images, `0x25 0x50 0x44` for
`text/plain` — so file contents can be classified even when the extension
lies:

```lateralus
let jpeg_header = [0xff, 0xd8, 0xff, 0xe0]
assert is_mime_type(jpeg_header, "image/jpeg")   // true
assert not is_mime_type(jpeg_header, "text/plain")  // false
```

## Known extensions

`isMimeTypeExtension` is membership testing against the same table — useful
for upload validation before any bytes are read:

```lateralus
assert is_mime_type_extension("png")    // true
assert is_mime_type_extension("xyz")    // false
```

## A note on running the example

The runner does not yet resolve `import mime` (the same harness gap as
`import stdlib.ranking`, tracked in issue #260), so — following the
established pattern in `examples/spiral_ranking.ltl` —
`examples/mime_tutorial.ltl` inlines a faithful mirror of the module's core
with an attribution header. The pinned test vectors assert exactly the
module's documented behaviour.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_mime_tutorial.ltl
python -m lateralus_lang run examples/mime_tutorial.ltl
```
