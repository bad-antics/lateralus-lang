# OAuth2 Encoding in Lateralus

`stdlib/oauth2.tl` builds the wire strings of the authorization code flow:
`percent_encode` (RFC 3986), `form_encode` (application/x-www-form-urlencoded),
and the PKCE helpers `pkce_verifier` / `strip_padding`.

## The fixed vectors

```lateralus
assert percent_encode("a b") == "a%20b"          // space → %20
assert percent_encode("a/b?c") == "a%2Fb%3Fc"    // reserved chars escaped
assert percent_encode("Abc-123_~.") == "Abc-123_~."  // unreserved untouched
assert strip_padding("Zg==") == "Zg"             // base64 padding off
```

Unreserved = `A–Z a–z 0–9 - _ . ~` — everything else becomes `%XX` of its
UTF-8 bytes. PKCE S256 challenges are `strip_padding(base64url(sha256(v)))`,
which is why padding removal is part of the core.

## Pinned vectors

All four values are pinned in `tests/stdlib_oauth2_tutorial.ltl`
(inline-mirror per #260; ASCII scope for the byte table).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_oauth2_tutorial.ltl
python -m lateralus_lang run examples/oauth2_tutorial.ltl
```
