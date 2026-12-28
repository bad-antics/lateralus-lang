---
title: "Base64 in Lateralus: encode, decode, and go URL-safe"
author: Godwin178
date: 2026-12-28
abstract: A hands-on tour of the stdlib/base64 module — RFC 4648 encoding and decoding, the URL-safe alphabet, validation, and size helpers — with a runnable example and pinned test vectors you can check byte-for-byte.
---

# Base64 in Lateralus: encode, decode, and go URL-safe

Base64 is the workhorse encoding of the internet: it turns arbitrary
bytes into plain ASCII text so they can travel through email headers,
JSON strings, URLs, and config files without anything mangling them.
Lateralus ships it in the standard library as `stdlib/base64.ltl`, a
small RFC 4648 implementation with seven public functions. This
tutorial walks through all of them, and every output shown is a
pinned test vector, so you can verify each claim yourself.

The runnable companion to this post is
[`examples/base64_tutorial.ltl`](../../examples/base64_tutorial.ltl):

```sh
lateralus run examples/base64_tutorial.ltl
```

## The 30-second version

```lateralus
import io
import base64

fn main() {
    let encoded = base64.encode("Lateralus")   // "TGF0ZXJhbHVz"
    let decoded = base64.decode(encoded)       // "Lateralus"
    io.println(encoded + " -> " + decoded)
}

main()
```

`encode` takes a string and returns its Base64 form; `decode` is the
exact inverse. That is genuinely most of what you need day to day —
the rest of the module exists for the cases where the details matter.

## Why the output looks like that

Base64 works on groups of three bytes. Three bytes are 24 bits, which
splits neatly into four groups of 6 bits. Each 6-bit group (a
"sextet", values 0–63) indexes into a 64-character alphabet:

```
ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/
```

So every 3 input bytes become 4 output characters — a fixed 33%
size overhead, which is the price of ASCII safety.

When the input length is not a multiple of three, the final group is
padded with `=` characters so the output length is always a multiple
of four:

| Input      | Output     | Padding |
|------------|------------|---------|
| `"f"`      | `"Zg=="`   | 2       |
| `"fo"`     | `"Zm8="`   | 1       |
| `"foo"`    | `"Zm9v"`   | 0       |
| `"foobar"` | `"Zm9vYmFy"` | 0     |

These are not arbitrary examples: they are the official test vectors
from [RFC 4648 section 10](https://www.rfc-editor.org/rfc/rfc4648#section-10),
and the companion example checks all of them:

```lateralus
check("encode(\"\")", base64.encode(""), "")
check("encode(\"f\")", base64.encode("f"), "Zg==")
check("encode(\"fo\")", base64.encode("fo"), "Zm8=")
check("encode(\"foo\")", base64.encode("foo"), "Zm9v")
check("encode(\"foob\")", base64.encode("foob"), "Zm9vYg==")
check("encode(\"fooba\")", base64.encode("fooba"), "Zm9vYmE=")
check("encode(\"foobar\")", base64.encode("foobar"), "Zm9vYmFy")
```

If you ever port this module or reimplement it, run those seven
vectors first — they catch alphabet-ordering and padding bugs
immediately.

## Decoding, and what it does not check

`decode` reverses the process: four sextets become three bytes, and
trailing `=` padding tells it how many of those bytes are real.

```lateralus
base64.decode("Zm9vYmFy")        // "foobar"
base64.decode("TGF0ZXJhbHVz")    // "Lateralus"
```

One honest caveat: `decode` assumes its input is well-formed. It
looks each character up in the alphabet and does the arithmetic; it
does not stop to validate. If the string comes from a user, a file,
or the network, check it first with `is_valid`:

```lateralus
if base64.is_valid(candidate) {
    let plain = base64.decode(candidate)
    // ... use plain
} else {
    // reject: wrong length, or a character outside the alphabet
}
```

`is_valid` checks the two things that matter structurally: the length
is a multiple of four, and every character is either in the alphabet
or is `=` padding. `"Zm9vYmFy"` passes; `"Zm9v!"` does not.

## Going URL-safe

Two alphabet characters, `+` and `/`, are trouble in URLs: `+` means
a space in a query string, and `/` starts a new path segment. RFC
4648 defines a URL- and filename-safe variant that swaps them for
`-` and `_`. The module exposes it as a matched pair:

```lateralus
base64.encode(">>>???")        // "Pj4+Pz8/"  — contains both + and /
base64.encode_url(">>>???")    // "Pj4-Pz8_"  — safe in a URL
base64.decode_url("Pj4-Pz8_")  // ">>>???"
```

`">>>???"` is a deliberately chosen example: its standard encoding
contains both problem characters, so you can see the substitution
happen. Use the URL-safe pair whenever the encoded value will sit in
a URL, a filename, or a JWT-style token; use the standard pair for
everything else. Just never mix them — `decode` on a URL-safe string
(or `decode_url` on a standard one) will silently produce garbage
for the swapped characters, which is exactly the kind of bug
`is_valid` cannot catch for you.

Note that padding is kept in both variants: `encode_url("f")` is
still `"Zg=="`. If a system you are talking to wants unpadded
Base64url (common in JWTs), strip the trailing `=` characters before
sending and re-pad to a multiple of four before decoding.

## Sizing buffers with the helpers

Two small helpers answer "how big will this be?" without encoding
anything:

```lateralus
base64.encoded_length(9)                 // 12
base64.decoded_length("TGF0ZXJhbHVz")    // 9
```

`encoded_length(n)` is `((n + 2) / 3) * 4` — round the input up to a
whole group of three, then four characters per group.
`decoded_length` works backwards from an encoded string, accounting
for up to two padding characters. Reach for these when you are
allocating a fixed buffer, enforcing a size limit on an upload, or
sanity-checking a payload before you decode it.

## Putting it together: a token round-trip

Here is the whole module in one small, realistic flow — encode a
payload for transport, validate what comes back, and decode it:

```lateralus
import io
import base64

fn main() {
    // Sender side: URL-safe, because this travels in a link.
    let payload = "hello world"
    let token = base64.encode_url(payload)
    io.println("token: " + token)              // aGVsbG8gd29ybGQ=

    // Receiver side: validate first, then decode.
    if base64.is_valid(token) {
        io.println("payload: " + base64.decode_url(token))
    } else {
        io.println("rejected: not valid base64")
    }
}

main()
```

## Cheat sheet

| Function | Purpose |
|----------|---------|
| `base64.encode(data)` | Standard RFC 4648 encoding |
| `base64.decode(encoded)` | Standard decoding (assumes valid input) |
| `base64.encode_url(data)` | URL-safe encoding (`+`→`-`, `/`→`_`) |
| `base64.decode_url(encoded)` | URL-safe decoding |
| `base64.is_valid(s)` | Length + alphabet check before decoding |
| `base64.encoded_length(n)` | Output size for `n` input bytes |
| `base64.decoded_length(encoded)` | Decoded size of an encoded string |

## Pinned test vectors

For anyone verifying an implementation against this module:

```
encode("")          = ""
encode("f")         = "Zg=="
encode("fo")        = "Zm8="
encode("foo")       = "Zm9v"
encode("foob")      = "Zm9vYg=="
encode("fooba")     = "Zm9vYmE="
encode("foobar")    = "Zm9vYmFy"
encode("Lateralus") = "TGF0ZXJhbHVz"
encode("hello world") = "aGVsbG8gd29ybGQ="
encode(">>>???")    = "Pj4+Pz8/"
encode_url(">>>???") = "Pj4-Pz8_"
```

The first seven are RFC 4648 section 10; the rest pin down this
module's behaviour on a longer string, a string with a space, and
the URL-safe substitution. All of them are exercised by
`examples/base64_tutorial.ltl`, which prints `ok` for each one it
confirms.

---

*Original work, MIT-licensed. Written with AI assistance and checked
against the RFC 4648 test vectors above.*
