# Hex & URL Encoding in Lateralus

`stdlib/encoding.ltl` implements the wire formats: `hex_encode`/`hex_decode`,
`base64_encode`/`base64_decode`, and `url_encode`/`url_decode`. The compiler
also ships `hex_encode` and `hex_decode` as built-in shims, so quick conversions
need no import.

## The fixed vector

```lateralus
assert hex_encode("Hi") == "4869"
assert hex_decode("4869") == b"Hi"
```

`hex_encode` lowercases; `hex_decode` returns a byte string. A compiler change
cannot silently alter the wire format — the vector is pinned in
`tests/stdlib_encoding_tutorial.ltl`.

## Padding neighbours

The sibling `fmt` module (see its own tutorial) shares the verification style:

```lateralus
assert pad_left("7", 3, "0") == "007"
assert pad_right("hi", 5, ".") == "hi..."
```

## Verify it

```text
python -m lateralus_lang check tests/stdlib_encoding_tutorial.ltl
python -m lateralus_lang run examples/encoding_tutorial.ltl
```
