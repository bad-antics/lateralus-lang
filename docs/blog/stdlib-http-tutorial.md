# stdlib.http without the network: URLs and status codes

`stdlib/http.ltl` is the HTTP client module: `get`/`post`/`put`/
`delete`/`patch`/`head`, JSON helpers, and a set of offline
utilities. This tutorial covers the offline half — `parse_url`,
`build_url`, `encode_uri`/`decode_uri`, and the response
classifiers — because those are deterministic: every output below
is pinned by the companion test file, and no request ever leaves
your machine.

Runnable companion: `examples/stdlib_http.ltl`
Pinned vectors: `tests/stdlib_http_tutorial.ltl` (33 assertions)

```sh
PYTHONPATH=. python3 -m lateralus_lang run examples/stdlib_http.ltl
PYTHONPATH=. python3 -m lateralus_lang run tests/stdlib_http_tutorial.ltl
# PASS 33 FAIL 0 / RESULT: PASS
```

## A note on running it today

On current main, `import http` does not resolve the stdlib module,
and `url_encode` / `url_decode` / `str_index_of` / `char_at` are not
defined in the Python-backend preamble, so `stdlib/http.ltl` cannot
run as-is. Following the inline-mirror pattern used by other stdlib
tutorial submissions, the example mirrors the offline functions
with an `http_` prefix and supplies those four primitives itself.
Delete the mirror once stdlib imports resolve; call sites stay the
same modulo the prefix.

## 1. Parsing a URL into six fields

`parse_url` returns a map with `scheme`, `host`, `port`, `path`,
`query`, and `fragment`. It peels the URL from the outside in:
fragment first, then query, then scheme, then path, then port.

```lateralus
let u = http_parse_url("https://example.com:8080/search?q=pearl&page=2#top")
// scheme=https host=example.com port=8080
// path=/search query=q=pearl&page=2 fragment=top
```

Defaults are explicit, never missing keys: no port means `0`, and
no path/query/fragment means `""`. A relative URL parses too —
`"/only/path?x=1"` gives empty scheme and host with the path kept.
That makes the result safe to index without existence checks,
which is the right trade for a small parser.

One quirk to know before you trust it with real input: the parser
splits on `#` and `?` and keeps only `parts[1]`, so a second `#`
or `?` — and everything after it — is silently dropped.
`https://h.example/p?a=1?b=2#x#y` parses to query `a=1` and
fragment `x`. The test file pins this behaviour so a future fix
will be a deliberate, visible change. Userinfo
(`user:pass@host`) and IPv6 literals are likewise out of scope:
the first `:` in the authority is read as the port separator.

## 2. Building a URL that cannot be injected

`build_url(base, params)` percent-encodes every key and value:

```lateralus
let params = {}
params["q"] = "a b&c=d"
params["page"] = 2
http_build_url("https://example.com/search", params)
// "https://example.com/search?q=a%20b%26c%3Dd&page=2"
```

The encoding is the point: a value containing `&` or `=` becomes
`%26`/`%3D`, so user input cannot smuggle in extra parameters.
Empty params return the base unchanged — no trailing `?`.
Parameter order follows map insertion order, so build the map in
the order you want on the wire.

## 3. Percent-encoding rules

`encode_uri` leaves the RFC 3986 unreserved set alone
(`A-Z a-z 0-9 - _ . ~`) and encodes everything else as uppercase
`%XX`. `decode_uri` accepts upper- or lowercase hex and leaves a
malformed escape (`%zz`) literal instead of failing — forgiving
on input, strict on output.

Two limits of the mirrored implementation, documented rather than
hidden: it is ASCII-only (bytes above `z`, including `%7E` for
`~`, are not decoded; `~` itself passes through unencoded), and
non-ASCII input encodes as `%3F`. If you need UTF-8
percent-encoding, that belongs in the runtime's `url_encode`
once it exists.

## 4. Classifying responses offline

The classifiers take the same response map the client returns
(`{"status": int, "body": str, "headers": map}`), so you can unit
test your handling code with fabricated responses:

```lateralus
http_is_ok(resp)            // 200 <= status < 300
http_is_redirect(resp)      // 300 <= status < 400
http_is_client_error(resp)  // 400 <= status < 500
http_is_server_error(resp)  // 500 <= status < 600
http_status_text(404)       // "Not Found"
http_status_text(418)       // "Unknown" — not in the table
```

Boundaries are half-open and pinned in the tests: 199 is not ok,
299 is, 300 is a redirect, 600 is neither client nor server
error. `status_text` covers 16 common codes and returns
`"Unknown"` for the rest rather than guessing.

## Where to go next

Once `http_request` and the JSON helpers run on your backend,
`get_json`/`post_json` compose directly with the pieces above:
build the URL with `build_url`, branch on `is_ok`, and log
`status_text(status)` on failure. The offline helpers are the
part you can test today — and the part most worth pinning,
because URL and status bugs are the ones that only show up in
production.
