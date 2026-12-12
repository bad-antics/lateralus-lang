# OAuth 2.0 + PKCE Helpers in Lateralus: stdlib/oauth2.ltl

## 1. Introduction

`stdlib/oauth2.ltl` implements the client side of the OAuth 2.0
authorization-code flow (RFC 6749) with PKCE (RFC 7636): URL-safe
percent-encoding, form bodies, PKCE verifier/challenge helpers, the
`/authorize` redirect URL, token/refresh/revoke request bodies, token
response normalisation, and constant-time CSRF `state` validation.

## 2. The `stdlib/oauth2.ltl` API

| Function | Notes |
|---|---|
| `new_client(...)` | Bundles client_id/secret, auth+token URLs, redirect_uri, scopes |
| `is_unreserved(ch)` | RFC 3986 unreserved set: `A-Z a-z 0-9 - _ . ~` |
| `percent_encode(s)` | UTF-8 bytes → `%XX` (uppercase hex) for non-unreserved |
| `form_encode(pairs)` | `application/x-www-form-urlencoded` body |
| `pkce_verifier(entropy)` | Pass-through — caller supplies ≥43 chars of entropy |
| `pkce_challenge_s256(v, sha256_bytes)` | `base64url_nopad(SHA256(v))`; SHA-256 is a caller hook |
| `strip_padding(s)` | Removes trailing `=` characters |
| `authorization_url(client, state, challenge, extra)` | Builds `/authorize` redirect |
| `token_request_body(client, code, verifier)` | Authorization-code token POST body |
| `refresh_request_body(client, refresh_token)` | Refresh-token POST body |
| `revoke_request_body(client, token, hint)` | RFC 7009 revocation body |
| `parse_token_response(json)` | Normalises a token JSON map to a fixed shape |
| `validate_state(expected, got)` | Length check + constant-time XOR compare |

## 3. Pinned Edge-Case Vectors

- **`keys()` preserves insertion order**, so `form_encode` and every
  `*_request_body` emit parameters in construction order —
  `token_request_body` always yields
  `grant_type, code, redirect_uri, client_id, [client_secret], [code_verifier]`.
- **Empty secrets/verifiers are omitted entirely** — a public client
  (PKCE-only) produces a body with no `client_secret` or
  `code_verifier` keys.
- **`authorization_url` omits both PKCE params** when the challenge
  argument is `""`; `extra` map entries are appended after the
  standard parameters.
- **`parse_token_response` whitelists keys**: only
  `access_token/refresh_token/id_token/token_type/expires_in/scope`
  survive; unknown fields are dropped and missing fields get defaults
  (`token_type` defaults to `"Bearer"`).
- **`validate_state` is not constant-time across lengths** — it
  early-returns `false` on length mismatch before the XOR loop, so it
  leaks length but not content.
- **`pkce_challenge_s256` takes a `sha256_bytes` hook** because the
  stdlib ships no SHA-256; `chr()`-based byte→char conversion means
  digest bytes ≥ 0x80 need care at the call site.

## 4. Runnable Example

`examples/oauth2_tutorial.ltl` builds a client, constructs an
authorization URL with PKCE, prints all three request bodies, and
round-trips a token response through `parse_token_response` —
run with `lateralus run examples/oauth2_tutorial.ltl`.

## 5. Exercises

1. Implement RFC 7636 Appendix B: verify that
   `base64url_nopad(SHA256(verifier))` for the RFC's example verifier
   equals `E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM`.
2. Add `device_authorization_request_body` (RFC 8628).
3. Write `expires_at(now, expires_in)` computing an absolute expiry.
4. Extend `parse_token_response` to surface `error`/`error_description`
   for RFC 6749 §5.2 error responses.
