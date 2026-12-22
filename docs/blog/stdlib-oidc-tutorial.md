# OIDC Discovery in Lateralus

`stdlib/oidc.tl` consumes OpenID Connect: `parse_discovery` normalises the
`.well-known/openid-configuration` document, `client_from_discovery` binds a
client to its endpoints, and `authorization_url` assembles the request.

## The fixed vectors

```lateralus
let doc = {}   // the discovery JSON as a map
doc["issuer"] = "https://idp.example"
doc["authorization_endpoint"] = "https://idp.example/authorize"
doc["token_endpoint"] = "https://idp.example/token"
doc["unknown_field"] = "dropped"

let d = parse_discovery(doc)
assert d["issuer"] == "https://idp.example"
assert d["authorization_endpoint"] == "https://idp.example/authorize"
// unknown keys are dropped — the result map is a fixed schema:
assert contains(keys(d), "unknown_field") == false
```

`parse_discovery` initialises every known key to `""`/`[]` and copies only
matching keys from the input — a whitelist, not a pass-through. That
behaviour (plus the endpoint strings) is pinned in
`tests/stdlib_oidc_tutorial.ltl` (inline-mirror per #260).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_oidc_tutorial.ltl
python -m lateralus_lang run examples/oidc_tutorial.ltl
```
