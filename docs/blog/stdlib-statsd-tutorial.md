# stdlib/statsd — StatsD wire protocol in Lateralus

`stdlib/statsd.ltl` builds and parses StatsD UDP lines:

```text
<metric-name>:<value>|<type>[|@<sample-rate>][|#tag1:v1,tag2:v2]
types: c counter · g gauge · ms timer · h histogram · s set · d distribution (DogStatsD)
```

## API

Builders — `counter(name, delta, rate, tags)`, `gauge(name, value, tags)`,
`gauge_delta(name, "+2", tags)` (sign must be in the string), `timer(name, ms,
rate, tags)`, `histogram(...)`, `distribution(...)`, `set_metric(name, member,
tags)` — each returns the wire line.

Parser — `parse_line(line) -> map | nil` with keys
`{name, value, kind, rate, tags}`; `rate` defaults `""`, `tags` defaults `[]`,
invalid lines (no colon / no `|type`) return `nil`.

## Walkthrough (pinned)

```text
counter("app.requests", 1, "", [])                       → app.requests:1|c
counter("app.requests", 5, "0.5", [["region","in"]])     → app.requests:5|c|@0.5|#region:in
gauge("mem.used", "73", [])                              → mem.used:73|g
gauge_delta("conn.delta", "+2", [])                      → conn.delta:+2|g
timer("db.query", "12", "", [])                          → db.query:12|ms
histogram("payload.bytes", "4096", "", [])               → payload.bytes:4096|h
distribution("latency", "88", "", [])                    → latency:88|d
set_metric("users.unique", "u42", [])                    → users.unique:u42|s

parse_line("app.requests:5|c|@0.5|#region:in,#dc:bom1")
  → name=app.requests · value=5 · kind=c · rate=0.5
    tags=[[region, in], [dc, bom1]]
parse_line("mem.used:73|g")   → kind=g, rate="", tags=[]
parse_line("no-colon")        → nil
```

## Files

- `examples/statsd_tutorial.ltl` — runnable demo
- `tests/stdlib_statsd_tutorial.ltl` — pinned vectors, 3 test fns

## Verify

```sh
python -m lateralus_lang check examples/statsd_tutorial.ltl   # ✓ OK
python -m lateralus_lang run   examples/statsd_tutorial.ltl   # prints pinned block
python -m lateralus_lang check tests/stdlib_statsd_tutorial.ltl
```

Pinned tests executed: **3/3 PASS**.

## Notes (honest)

- The parser path needs `index_of`, `split`, `char_at` — none exist as runner
  builtins today, so the mirror carries small local implementations (`slice`
  does double duty as the string slicer).
- Tag values containing `,` or `|` are not escaped by the stdlib — pin the
  simple case, don't ship unescaped tags to production daemons.
