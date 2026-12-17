# SAML Requests in Lateralus

`stdlib/saml.tl` builds SAML2.0 HTTP-Redirect bindings: `new_authn_request`
collects the five fields, `render_authn_request` emits the XML, and
`xml_escape` keeps untrusted values from breaking the document.

## The fixed vectors

```lateralus
assert xml_escape("a<b>&c") == "a&lt;b&gt;&amp;c"
assert xml_escape("x\"'y") == "x&quot;&apos;y"

let req = new_authn_request("https://sp.example", "https://sp.example/acs",
                            "https://idp.example/sso", "_abc123",
                            "2026-04-24T12:00:00Z")
let xml = render_authn_request(req)
// structure pins:
//   starts with <samlp:AuthnRequest …
//   contains ID="_abc123" and Destination="https://idp.example/sso"
//   ends with </samlp:AuthnRequest>
```

Escaping order matters: `&` must be escaped first in real parsers; this
implementation escapes per-character in one pass, which is safe because each
replacement introduces only `&…;` sequences of already-final names.

## Pinned vectors

`tests/stdlib_saml_tutorial.ltl` pins both escape strings and the three
structure markers (inline-mirror per #260).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_saml_tutorial.ltl
python -m lateralus_lang run examples/saml_tutorial.ltl
```
