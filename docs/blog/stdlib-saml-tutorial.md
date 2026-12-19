# SAML 2.0 Helpers in Lateralus: stdlib/saml.ltl

## 1. Introduction

`stdlib/saml.ltl` implements the *protocol envelope* of SAML 2.0
browser SSO: AuthnRequest/LogoutRequest XML rendering, the
HTTP-Redirect and HTTP-POST bindings, and a deliberately shallow
response parser that extracts envelope fields before the assertion
is handed to a real XML-DSig verifier. It does **not** implement
XML signatures.

## 2. The `stdlib/saml.ltl` API

| Function | Notes |
|---|---|
| `new_authn_request(...)` | Builds the request map (entity id, ACS, IdP SSO, id, instant) |
| `render_authn_request(req)` | Emits the `<samlp:AuthnRequest>` document |
| `render_logout_request(...)` | Emits `<samlp:LogoutRequest>`; `SessionIndex` only when non-empty |
| `redirect_binding_url(xml, deflate_raw, relay_state, dest)` | DEFLATE hook → base64-nopad → `SAMLRequest` query param |
| `post_binding(xml, dest, relay_state)` | Returns `[base64_padded, auto-submit form HTML]` |
| `parse_response(xml)` | Whitelist map: id/in_response_to/destination/issue_instant/status_code/name_id/assertion |
| `is_success(resp)` | Exact match on the Success status URI |
| `xml_escape(s)` | `& < > " '` → entities |
| `attr_of(xml, local, attr)` | First `attr="..."` on `<local`/`<saml:local`/`<samlp:local` |
| `between_tags(xml, local)` | Bare-tag text extraction only — see quirks |
| `extract_assertion(xml)` | First `<saml:Assertion`…`</saml:Assertion>` slice |
| `index_of_from(s, needle, start)` | Index-of from offset; `-1` when absent |

## 3. Pinned Edge-Case Vectors

- **`xml_escape` covers all five XML entities** — `<`, `>`, `&`,
  `"`, `'` become `&lt; &gt; &amp; &quot; &apos;`.
- **`render_authn_request` output is byte-exact deterministic** —
  fixed attribute order, transient NameIDPolicy, HTTP-POST
  ProtocolBinding; entity values are XML-escaped.
- **`redirect_binding_url` strips base64 padding** then runs it
  through `oauth2_form_encode`, so `+` becomes `%2B` in the query —
  a real AuthnRequest almost always contains `+` or `/` after
  DEFLATE.
- **Quirk — double `?`**: the destination is concatenated with `"?"`
  unconditionally; pass a bare SSO URL or the result is malformed.
- **`post_binding` keeps base64 padding** (`=` stays) because it is
  form-encoded inside HTML, not a URL query.
- **`between_tags` requires a bare tag** — `<saml:NameID
  Format="…">value</saml:NameID>` returns `""` because the scanner
  only looks for `<saml:NameID>` exactly. Real IdP responses almost
  always carry attributes, so `parse_response`'s `name_id` field is
  unreliable in production.
- **`attr_of` tries `<local `, `<saml:local `, `<samlp:local `** —
  the trailing space means self-closing and attribute-bearing tags
  both work, but a `<local>` tag with no attributes is missed.
- **`is_success` is an exact string match** on
  `urn:oasis:names:tc:SAML:2.0:status:Success`.

## 4. Runnable Example

`examples/saml_tutorial.ltl` renders an AuthnRequest and a
LogoutRequest, builds both bindings, and parses a response envelope —
run with `lateralus run examples/saml_tutorial.ltl`.

## 5. Exercises

1. Add a `deflate_raw` adapter and verify Redirect-binding
   round-trip against a real IdP.
2. Extend `between_tags` to tolerate attributes (scan to `>` then
   back).
3. Write `parse_assertion_attributes` extracting
   `Issuer/Subject/Conditions` windows for the XMLDSig handoff.
4. Implement `validate_in_response_to` checking the request id
   against the response.
