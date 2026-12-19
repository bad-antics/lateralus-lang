# OpenID Connect Helpers in Lateralus: stdlib/oidc.ltl

## 1. Introduction

`stdlib/oidc.ltl` layers OpenID Connect on top of `stdlib/oauth2.ltl`
and `stdlib/jwt.ltl`: discovery-document parsing, client binding with
mandatory `openid` scope, authorization URLs carrying `nonce` + PKCE,
id_token claim validation, `at_hash` computation, and RP-initiated
logout URLs.

## 2. The `stdlib/oidc.ltl` API

| Function | Notes |
|---|---|
| `parse_discovery(doc)` | Whitelists 9 OIDC discovery fields; unknown keys dropped |
| `client_from_discovery(...)` | Wraps `oauth2_new_client`; prepends `"openid"` if absent |
| `authorization_url(client, state, nonce, pkce)` | Delegates to oauth2; appends `nonce` as an extra param |
| `verify_id_token(token, key, alg, iss, aud, nonce, now)` | Delegates signature check to `jwt_verify_hmac`, then checks iss/aud/nonce |
| `at_hash_s256(token, sha256_bytes)` | OIDC Core §3.1.3.6 left-half hash; SHA-256 is a caller hook |
| `base64_encode_url_str(s)` | Wraps `base64_encode_url` (keeps `=` padding) |
| `end_session_url(disco, hint, redirect, state)` | RP-initiated logout; `""` if endpoint absent |

## 3. Pinned Edge-Case Vectors

- **`parse_discovery` is a whitelist copy** — `issuer`,
  `authorization_endpoint`, `token_endpoint`, `userinfo_endpoint`,
  `jwks_uri`, `end_session_endpoint`, `scopes_supported`,
  `response_types_supported`, and
  `id_token_signing_alg_values_supported` survive; everything else
  is dropped and missing fields default to `""`/`[]`.
- **`client_from_discovery` only prepends `openid` when missing** —
  `["email","openid"]` stays `["email","openid"]`; it does not
  de-duplicate or re-sort.
- **Parameter order in URLs is deterministic**: oauth2's standard
  params (`response_type, client_id, redirect_uri, scope, state,
  code_challenge, code_challenge_method`) come first; OIDC `nonce`
  is appended via the `extra` map.
- **`end_session_url` omits optional params** when
  `post_logout_redirect_uri`/`state` are empty, and returns `""`
  entirely when the discovery doc lacks `end_session_endpoint`.
- **`verify_id_token` caveats** (see issue #1063): it accepts missing
  `exp`/`sub`, compares `aud` by iterating list elements only after a
  string equality check, and ignores `now_s` for expiry in some paths.
  Treat it as a claims checker, not a hardened verifier.
- **`at_hash_s256` needs a `sha256_bytes` hook** — the stdlib ships
  no SHA-256; the hook must return raw digest bytes as a list.

## 4. Runnable Example

`examples/oidc_tutorial.ltl` parses a discovery doc, binds a client,
builds an authorize URL with nonce+PKCE, prints a logout URL, and
shows the base64url helper — run with
`lateralus run examples/oidc_tutorial.ltl`.

## 5. Exercises

1. Write `pkce_pair()` generating a verifier + S256 challenge once a
   SHA-256 hook is available.
2. Extend `verify_id_token` to enforce `exp`/`iat`/`nbf` against
   `now_s`.
3. Add `userinfo_request` building an authenticated GET to
   `userinfo_endpoint`.
4. Implement `at_hash` for `ES256` (SHA-256 truncated differently per
   alg family).
