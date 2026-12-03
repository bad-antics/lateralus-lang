# DogStatsD Metrics in Lateralus: stdlib/statsd.ltl

## 1. Introduction

`stdlib/statsd.ltl` encodes and parses **DogStatsD** metric lines —
the text protocol used by Datadog agents and StatsD-compatible
collectors. Builders emit `name:value|kind[@rate][|#tags]`; the
parser splits a line back into `{name, value, kind, rate, tags}`.

## 2. Metric Kinds

| Builder | Kind suffix | Rate? |
|---|---|---|
| `counter(name, delta, rate, tags)` | `\|c` | yes |
| `gauge(name, value, tags)` | `\|g` | no |
| `gauge_delta(name, delta, tags)` | `\|g` | no (emits same as gauge) |
| `timer(name, ms, rate, tags)` | `\|ms` | yes |
| `histogram(name, value, rate, tags)` | `\|h` | yes |
| `distribution(name, value, rate, tags)` | `\|d` | yes |
| `set_metric(name, member, tags)` | `\|s` | no |

## 3. Pinned Edge-Case Vectors

- **Omission rules**: `rate == ""` emits no `|@…`; `tags == []`
  emits no `|#…`. `counter("hits",3,"",[])` → `"hits:3|c"`.
- **Rate**: `counter("hits",3,"0.5",…)` → `…|c|@0.5|#…` (rate before
  tags).
- **Tags** are `[[key, value], …]` pairs in order; empty value
  renders key-only:
  `[["env","prod"],["dc",""]]` → `|#env:prod,dc`.
- **Negative deltas** pass through: `counter("hits",-1,…)` →
  `"hits:-1|c"`.
- **`gauge_delta`** emits `|g` identical to `gauge` — there is no
  distinct delta kind in this implementation.
- **`parse_line`** requires `name:value|kind`: returns `nil` when
  there is no `:` or fewer than two `|`-separated parts after it.
  Rate/tags sections are optional and parsed positionally.
- **`parse_tags_str`** splits on `,`, then first `:` →
  `[key, value]`; no colon → `[key, ""]`.

## 4. Runnable Example

`examples/statsd_tutorial.ltl` emits four metric types with tags
and a sampling rate, then parses one back — run with
`lateralus run examples/statsd_tutorial.ltl`.

## 5. Exercises

1. Add `events(name, text, tags)` (`\|e`) and `service_check` (`\|sc`).
2. Write `parse_line_strict` validating kind ∈ {c,g,ms,h,s,d}.
3. Implement `batch(lines)` joining with `\n` for UDP payloads.
4. Add escaping for `,`/`|`/`#` inside tag values.
