# stdlib/amqp: AMQP 0-9-1 framing in Lateralus

A hands-on tutorial for `stdlib/amqp.ltl` — the module that speaks the
RabbitMQ wire protocol, one frame at a time. By the end you will have
built the bytes a client sends first (protocol header, handshake,
publish), re-parsed them with `parse_frame`, and learned the three
places where the current module will bite you.

Companion files: `examples/amqp_tutorial.ltl` (runnable end to end),
`tests/stdlib_amqp_tutorial.ltl` and `tests/test_amqp_tutorial.py`
(pinned test vectors — every byte list in this post is asserted there).

> Reading + typing time: ~30 minutes. No broker, no network, no
> RabbitMQ needed — everything below runs offline against byte lists.

---

## 0. What this module is (and is not)

AMQP 0-9-1 is a stream of **frames**. `stdlib/amqp.ltl` is a *codec*
for that stream: it encodes and decodes frames, and builds the
method frames for the connection handshake and for `Basic.Publish`.
It is not a client: there is no socket, no `connect()`, no consume
loop, no field-table support beyond the empty table. If you want to
talk to a real broker, you still need a transport that sends the byte
lists this module produces and feeds replies back into `parse_frame`.

The whole protocol fits in one picture:

```
type : u8      (1=method, 2=header, 3=body, 8=heartbeat)
chan : u16     (0 = connection-level)
size : u32     (payload length)
payload : size bytes
FRAME_END : 0xCE (206)
```

Methods add their own header inside the payload:
`(class_id: u16, method_id: u16, args...)`. Class 10 is Connection,
20 is Channel, 60 is Basic. The module's constants —
`frame_method()`, `class_connection()`, `method_connection_start_ok()`
and friends — exist so you never have to memorise those numbers.

---

## 1. Setup

```bash
git clone https://github.com/bad-antics/lateralus-lang
cd lateralus-lang
python3 -m lateralus_lang run examples/amqp_tutorial.ltl
```

Expected output (exact — the test suite pins every line):

```
[65, 77, 81, 80, 0, 0, 9, 1]
[1, 0, 0, 0, 0, 0, 36, 0, 10, 0, 11, 0, 0, 0, 0, 5, 80, 76, 65, 73, 78, 0, 0, 0, 12, 0, 103, 117, 101, 115, 116, 0, 103, 117, 101, 115, 116, 5, 101, 110, 95, 85, 83, 206]
[1, 0, 0, 0, 0, 0, 8, 0, 10, 0, 40, 1, 47, 0, 0, 206]
[1, 0, 1, 0, 0, 0, 5, 0, 20, 0, 10, 0, 206]
[1, 0, 1, 0, 0, 0, 22, 0, 60, 0, 40, 0, 0, 4, 108, 111, 103, 115, 9, 97, 112, 112, 46, 101, 114, 114, 111, 114, 1, 206, 2, 0, 1, 0, 0, 0, 14, 0, 60, 0, 0, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0, 206, 3, 0, 1, 0, 0, 0, 10, 100, 98, 32, 116, 105, 109, 101, 111, 117, 116, 206]
1
1
30
2
1
22
3
1
18
['PLAIN', 6]
['hello', 9]
```

If `import amqp` fails on your checkout, read section 5.1 first —
that is a known bug, not a typo in the example.

---

## 2. The API map

| Group | Functions | What they do |
|---|---|---|
| Constants | `frame_method/header/body/heartbeat/end`, `class_connection/channel/exchange/queue/basic`, `method_connection_start/start_ok/tune/tune_ok/open/open_ok`, `method_channel_open/open_ok`, `method_basic_publish/deliver` | The numbers, as functions, so call sites read like the spec |
| Primitive codecs | `enc_u8/u16/u32/u64`, `dec_u8/u16/u32`, `enc/dec_short_str`, `enc/dec_long_str` | Big-endian integers; `shortstr` = 1-byte length + bytes, `longstr` = 4-byte length + bytes |
| Wire start | `protocol_header()` | The 8 bytes every client sends first |
| Envelope | `frame()`, `method_frame()`, `parse_frame()` | Wrap a payload in a frame; parse one frame out of a buffer |
| Handshake | `empty_table()`, `plain_auth()`, `connection_start_ok()`, `connection_tune_ok()`, `connection_open()`, `channel_open()` | Argument builders for the handshake methods |
| Publish | `basic_publish_args()`, `content_header()`, `publish_frames()` | The method + header + body triple for one message |

Note what is missing on purpose: decoders return `[value, next_index]`
pairs (for example `dec_u8([1, 2], 0)` is `[1, 1]`), while
`parse_frame` returns a map `{type, channel, payload, consumed}` or
`nil` when the buffer is short or the end byte is wrong. That split is
the whole design: primitives are dumb and total, `parse_frame` is
where validation lives.

---

## 3. The protocol header: 8 bytes that say "AMQP 0-9-1"

```ltl
println(amqp.protocol_header())
// [65, 77, 81, 80, 0, 0, 9, 1]
```

`65, 77, 81, 80` is ASCII `"AMQP"`, then `0x00`, then major `0`,
minor `9`, revision `1`. A broker that does not answer with its own
`Connection.Start` method frame after these 8 bytes is not speaking
AMQP 0-9-1. Nothing in the module sends these bytes anywhere — they
are a value you hand to your transport.

---

## 4. The handshake, byte by byte

The example builds the three frames a client sends after the
broker's `Connection.Start`:

```ltl
let auth = amqp.plain_auth("guest", "guest")
let start_ok = amqp.method_frame(0, amqp.class_connection(),
    amqp.method_connection_start_ok(),
    amqp.connection_start_ok("PLAIN", auth, "en_US"))
```

`plain_auth` is the SASL PLAIN response: `"\0" + user + "\0" +
password` as raw bytes — `[0, 103, 117, 101, 115, 116, 0, 103, 117,
101, 115, 116]` for guest/guest. `connection_start_ok` packs the
arguments in spec order: empty client-properties table
(`empty_table()` = `[0, 0, 0, 0]`), mechanism as a short string,
response as a long string, locale as a short string. Read the
resulting 44-byte frame left to right:

```
[1,                      // frame type: method
 0, 0,                   // channel 0 (connection-level)
 0, 0, 0, 36,            // payload size: 36
 0, 10,                  // class 10: Connection
 0, 11,                  // method 11: StartOk
 0, 0, 0, 0,             // empty client-properties table
 5, 80, 76, 65, 73, 78,  // shortstr "PLAIN"
 0, 0, 0, 12,            // longstr length 12
 0, 103, 117, 101, 115, 116, 0, 103, 117, 101, 115, 116,  // \0guest\0guest
 5, 101, 110, 95, 85, 83,// shortstr "en_US"
 206]                    // FRAME_END
```

`connection_open("/")` is the same shape at 16 bytes — vhost `"/"`
as a short string, an empty reserved short string, and a reserved
`0x00` byte — and `channel_open()` on channel 1 is 13 bytes: class
20, method 10, one empty short string. `connection_tune_ok(0, 131072,
60)` shows the negotiation reply: channel-max 0 (no limit), frame-max
131072, heartbeat 60 seconds, packed as `[0, 0, 0, 2, 0, 0, 0, 60]`.

The lesson of this section is the shape, not the values: every
method frame is `frame(1, chan, enc_u16(class) + enc_u16(method) +
args)`, and every argument is one of the primitive codecs. Once you
can read one frame this way you can read them all.

---

## 5. Publishing: one message, three frames

```ltl
let body = bytes_of("db timeout")
let frames = amqp.publish_frames(1, "logs", "app.error", true, false, body)
```

`publish_frames` returns a single 70-byte list: three frames back to
back. Split it with `parse_frame` and the structure falls out:

| Frame | Type | Channel | Consumed | Contents |
|---|---|---|---|---|
| 1 | 1 (method) | 1 | 30 | class 60, method 40, `basic_publish_args` |
| 2 | 2 (header) | 1 | 22 | `content_header(10)` |
| 3 | 3 (body) | 1 | 18 | `db timeout` |

`basic_publish_args("logs", "app.error", true, false)` is `[0, 0, 4,
108, 111, 103, 115, 9, 97, 112, 112, 46, 101, 114, 114, 111, 114,
1]`: reserved `u16` 0, exchange and routing key as short strings,
and a flags byte — bit 0 is `mandatory`, bit 1 is `immediate`, so
`true, false` gives `1`. `content_header(10)` is `[0, 60, 0, 0, 0, 0,
0, 0, 0, 0, 0, 10, 0, 0]`: class 60, weight 0, body size as `u64`
(10), property flags `u16` 0 — all properties at their defaults,
which is why the header frame is this small.

The re-parse loop in the example is the pattern to copy for any
stream consumer:

```ltl
let i = 0
while i < len(frames) {
    let f = amqp.parse_frame(frames, i)
    if f == nil {
        println("parse failed")
        i = len(frames)
    } else {
        println(f["type"])
        println(f["channel"])
        println(f["consumed"])
        i = i + f["consumed"]
    }
}
```

`parse_frame` returns `nil` — never an exception — when fewer than 8
bytes remain, when the declared payload runs past the buffer, or
when the byte after the payload is not `0xCE`. That is the contract
to build a stream parser on: keep unparsed bytes, append as they
arrive, call `parse_frame` again. Two pinned vectors guard it:
`parse_frame([1, 0], 0)` is `nil`, and a heartbeat frame with its
end byte zeroed is `nil`.

---

## 6. What can go wrong

This module is small enough to read in one sitting, and honest
enough to show you its sharp edges if you run it instead of just
reading it. Everything in this section was reproduced against the
current tree; the fixes and workarounds are part of this PR where
noted.

### 6.1 Importing the module fails on current main

On `main` at `f346caf`, no spelling of the import works:

```ltl
import amqp
// transpiles to `import amqp as amqp` -> ModuleNotFoundError: No module named 'amqp'

import stdlib.amqp
// silently dropped ("resolved via preamble shims") -> NameError: name 'amqp' is not defined
```

Before PR #1309, *no* `stdlib/*.ltl` module could be used from a
program at all — `import logfmt` either became a Python import or
was dropped with that comment, and helpers the stdlib modules call
(`bytes_of`, `chr`, `str_of_bytes` and friends) did not exist in the
generated preamble, so programs died with `NameError` at runtime.
#1309 embeds each stdlib module's transpiled source in the output,
so `import amqp`, `import stdlib.amqp` and
`from stdlib.amqp import frame` all bind. This tutorial was verified
against that branch; the pytest driver skips the run-based tests
(with that reason) until #1309 merges.

One more trap, from issue #1051's own reproducer: it opens with
`import "stdlib/amqp"`, which is a `ParseError` on current main
(`expected module name (got STRING 'stdlib/amqp')`). The quoted form
is not valid Lateralus. Use `import amqp`.

### 6.2 A parameter named `channel` becomes a Channel object

This one is stranger, and it is fixed in this PR. The parser reads a
bare `channel` in expression position as the v1.6
`channel<T>(capacity)` concurrency primitive (`parser.py`,
`ChannelExpr`) — even when `channel` is a parameter name. So the
original `frame()`:

```ltl
pub fn frame(ftype: int, channel: int, payload: list) -> list {
    return enc_u8(ftype) + enc_u16(channel) + ...
}
```

transpiled to `enc_u16(_Channel(0))` and died at runtime:

```
TypeError: unsupported operand type(s) for >>: 'Channel' and 'int'
```

`frame`, `method_frame` and `publish_frames` were all broken this
way — the module's core could not build a single frame. The fix in
this PR is minimal and local: the parameter is spelled `chan` in
those three functions (plus a comment at the frame section saying
why). The transpiled module now contains no `_Channel(` at all, and
`tests/test_amqp_tutorial.py::test_amqp_transpiled_has_no_channel_expr`
pins that. The parser-side fix — only treat `channel` as a primitive
when it is followed by `(` or `<` — is a follow-up for the compiler,
not this tutorial. Note that `channel_max` in `connection_tune_ok`
and the `"channel"` map key in `parse_frame` were never affected:
only the bare identifier `channel` is hijacked.

### 6.3 The wire bugs in #1051 are still open

Issue #1051 (open since 2026-11-26) reports three real defects in
the string codecs, all still present in `main` at `f346caf` and all
reproduced while writing this tutorial:

1. **`enc_short_str` silently wraps lengths >= 256.** A 256-byte
   string encodes to a length byte of `0` followed by all 256 bytes
   (257 bytes total), desynchronising the whole frame stream — the
   AMQP `shortstr` limit is 255 octets, and the encoder must reject
   longer input instead of masking with `& 0xff`.
2. **`dec_short_str` / `dec_long_str` crash on truncated input.**
   `dec_short_str([10, 65, 66], 0)` and
   `dec_long_str([0, 0, 0, 10, 65, 66], 0)` both raise
   `IndexError: list index out of range` instead of returning `nil`
   the way `parse_frame` does. Neither decoder checks `i + n <=
   len(buf)` before indexing.
3. **Multi-byte UTF-8 is corrupted.** `dec_short_str([5, 0x63, 0x61,
   0x66, 0xc3, 0xa9], 0)` returns `'cafÃ©'` instead of `'café'`:
   the decoder builds the string one byte at a time with `chr()`,
   so each UTF-8 byte becomes its own Latin-1 character. Same for
   `dec_long_str`.

Until #1051 is fixed, keep every string you feed these codecs ASCII
and short, validate lengths before decoding, and treat a decoder
crash as "truncated input" in your own code. Fixing #1051 itself is
a separate (and very welcome) contribution — this tutorial only
documents it.

### 6.4 `lateralus test` is broken on main — for every file

`python -m lateralus_lang test tests/stdlib_spiral_wave_1.ltl`
crashes with `AttributeError: 'CompileResult' object has no
attribute 'code'` (`__main__.py`, in the `test` subcommand) — the
runner reads `result.code`, but `CompileResult` carries
`python_src`. That is why the pinned vectors in
`tests/stdlib_amqp_tutorial.ltl` are driven from pytest
(`tests/test_amqp_tutorial.py`) instead of the CLI, and why the
`.ltl` file is written in the same `pub fn test_*() -> bool` style
as the spiral-wave tests: the moment the CLI is fixed, the vectors
run there too, unchanged.

### 6.5 What the module does not do

- No field tables beyond the empty one: `connection_start_ok`
  sends no client properties, and there is no table encoder for
  `longstr`/`bool`/`timestamp` values.
- No content-header properties: `content_header` always sets the
  property-flags word to 0, so you cannot set content-type,
  delivery-mode, priority or headers.
- No consuming: there is `method_basic_deliver` (60) as a constant,
  but no `Basic.Consume`/`Basic.Get` builder and no delivery
  parser — `parse_frame` gives you the payload, you decode the
  method yourself.
- No transport, no TLS, no heartbeat timer. A heartbeat is just
  `frame(8, 0, [])` = `[8, 0, 0, 0, 0, 0, 0, 206]`; sending it on
  schedule is your program's job.

---

## 7. Try it yourself

1. **Heartbeat.** Build `frame(8, 0, [])` and parse it back. Then
   corrupt one byte and watch `parse_frame` return `nil`.
2. **A second publish.** Publish `"ok"` on exchange `""` with
   routing key `"health"` on channel 2, and hand-compute the
   expected bytes before you run it.
3. **A truncated stream.** Take the 70-byte publish triple, drop
   the last 5 bytes, and walk it with `parse_frame`. Which frames
   parse, and where does it stop?
4. **Fix #1051.** Add the bounds check to `dec_short_str`, reject
   lengths over 255 in `enc_short_str`, and decode UTF-8 properly —
   then extend `tests/stdlib_amqp_tutorial.ltl` with vectors for
   each. That is a separate PR; the reproducer outputs in section
   6.3 are your starting vectors.

---

## 8. Running the tests

```bash
python -m pytest tests/test_amqp_tutorial.py -v
```

On current main: 2 passed, 2 skipped — the skips are the run-based
tests waiting on PR #1309 (section 6.1). With #1309 applied: 4
passed, including the full example output and all 19 vectors in
`tests/stdlib_amqp_tutorial.ltl`.
