# WebSocket frames without a network: a tour of `stdlib.websocket`

WebSocket applications spend most of their time reading and writing a very
small wire format. Every text message, binary message, ping, pong, and close
notice is wrapped in an RFC 6455 frame. `stdlib/websocket.ltl` implements that
codec and the `Sec-WebSocket-Accept` handshake calculation without opening a
socket.

Keeping the codec separate from network I/O makes it straightforward to test:
bytes go in, a frame description comes out. This tutorial walks through the
handshake helper, encodes and decodes the RFC's worked examples, and finishes
with a pinned vector suite you can run locally.

## Running the example

From the repository root, run:

```sh
python scripts/run_stdlib_tutorial.py websocket examples/stdlib_websocket.ltl
python scripts/run_stdlib_tutorial.py websocket tests/stdlib_websocket_tutorial.ltl
```

The runner prepends `stdlib/websocket.ltl` to the tutorial file and supplies
shims for the byte-oriented builtins used by modules from this stdlib wave.
That avoids relying on package installation or network services. The first
command prints the demonstration below; the second runs eight pinned checks.

```text
=== stdlib.websocket: RFC 6455 codec ===
handshake_accept=s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
client_frame=818537fa213d7f9f4d5158
decoded_fin=1
decoded_opcode=1
decoded_masked=4
decoded_payload=Hello
decoded_consumed=11
server_frame=810548656c6c6f
```

## From an HTTP upgrade to `Sec-WebSocket-Accept`

The client sends an HTTP upgrade request containing a base64-encoded
`Sec-WebSocket-Key`. The server appends the fixed GUID
`258EAFA5-E914-47DA-95CA-C5AB0DC85B11`, hashes the result with SHA-1, and
base64-encodes the 20-byte digest.

`compute_accept` performs those last three steps:

```lateralus
from stdlib.websocket import compute_accept

let key = "dGhlIHNhbXBsZSBub25jZQ=="
print(compute_accept(key))
```

For the RFC 6455 section 1.3 example, the output is
`s3pPLMBiTxaQ9kYGzzhZRbK+xOo=`. `accept_guid()` returns the magic GUID if you
want to show the concatenation in a server implementation.

The module stops at the header value. Sending the HTTP `101 Switching
Protocols` response, validating the request, and performing TLS remain the
caller's responsibility.

## The six bytes that describe a frame

A frame begins with two bytes followed by an optional extended length, an
optional mask, and the payload.

```text
byte 0:  FIN (1 bit) | RSV1 RSV2 RSV3 (3 bits) | opcode (4 bits)
byte 1:  MASK (1 bit) | payload length (7 bits)
...      extended length, then mask key, then payload
```

- `FIN` is `1` on the final fragment of a message and `0` on earlier fragments.
- `opcode` identifies the payload: `0x1` text, `0x2` binary, `0x0`
  continuation, `0x8` close, `0x9` ping, and `0xA` pong.
- `MASK` is `1` on frames sent by clients. A masked frame has a four-byte key,
  and payload byte `i` is XORed with `mask[i % 4]`.
- Lengths 0 through 125 fit in the seven-bit field. The value 126 selects a
  16-bit extended length; 127 selects a 64-bit extended length.

The module exposes symbolic constants through `op_text()`, `op_binary()`,
`op_continuation()`, `op_close()`, `op_ping()`, and `op_pong()`, so the code
does not need to repeat magic numbers.

## Encoding: servers speak unmasked, clients speak masked

`encode_frame(fin, opcode, payload)` returns the wire bytes for an unmasked
server-to-client frame. `payload` is a list of byte values. The RFC's "Hello"
example is:

```lateralus
from stdlib.websocket import encode_frame, op_text

let payload = [0x48, 0x65, 0x6c, 0x6c, 0x6f]
let wire = encode_frame(1, op_text(), payload)
// wire is [0x81, 0x05, 0x48, 0x65, 0x6c, 0x6c, 0x6f]
```

The first byte, `0x81`, combines `FIN=1` with opcode `1`. The second byte,
`0x05`, is the payload length.

Client-to-server frames must use `encode_masked(fin, opcode, payload, mask_key)`.
The key must be four bytes. With the RFC's key `37 fa 21 3d`:

```lateralus
from stdlib.websocket import encode_masked, op_text

let hello = [0x48, 0x65, 0x6c, 0x6c, 0x6f]
let mask = [0x37, 0xfa, 0x21, 0x3d]
let masked = encode_masked(1, op_text(), hello, mask)
// 81 85 37 fa 21 3d 7f 9f 4d 51 58
```

The mask is not a security feature meant to replace TLS; it exists to prevent
cache-poisoning proxies from mistaking WebSocket traffic for HTTP. Browsers
generate unpredictable masks for each frame. A server-side codec must reject
unmasked frames received from a client.

## Decoding and keeping frame boundaries

`decode_frame(buf)` reads one frame from the start of a byte list. It returns a
map with five keys, or `nil` when the buffer does not yet contain the whole
frame and mask:

| Key | Meaning |
| --- | --- |
| `fin` | `1` for a final fragment, `0` otherwise |
| `opcode` | numeric RFC 6455 opcode |
| `mask` | four-byte mask key, or `[]` for an unmasked frame |
| `payload` | unmasked payload as a list of bytes |
| `consumed` | number of bytes occupied by this frame |

For the RFC's masked "Hello" frame:

```lateralus
from stdlib.websocket import decode_frame, op_text

let wire = [0x81, 0x85, 0x37, 0xfa, 0x21, 0x3d,
            0x7f, 0x9f, 0x4d, 0x51, 0x58]
let frame = decode_frame(wire)

print(str(frame["fin"]))             // 1
print(str(frame["opcode"] == op_text())) // true
print(str(frame["consumed"]))       // 11
```

`consumed` is what makes the codec usable on a stream. If your buffer holds
multiple frames, decode at offset zero and then keep the bytes from
`consumed` onward for the next call. A TCP-style stream can split anywhere, so
a real reader should accumulate bytes until `decode_frame` returns a map
instead of `nil`.

Control frames are decoded the same way. The RFC's unmasked ping is:

```text
in:       89 05 48 65 6c 6c 6f
expected: fin=1, opcode=9, payload="Hello", consumed=7
```

## Fragmentation is reported, not reassembled

Large messages may arrive as several frames. The first frame has `FIN=0` and
the original opcode; later frames have the continuation opcode `0x0`. The
final continuation sets `FIN=1`.

The RFC's split "Hel" + "lo" example shows what the codec returns:

```lateralus
let first = decode_frame([0x01, 0x03, 0x48, 0x65, 0x6c])
let second = decode_frame([0x80, 0x02, 0x6c, 0x6f])

// first:  fin=0, opcode=0x1, payload="Hel", consumed=5
// second: fin=1, opcode=0x0, payload="lo",  consumed=4
```

The module deliberately does not keep per-connection state. An application
that needs complete messages must buffer payloads until `fin` is `1`, keep the
message's initial opcode, and enforce a maximum message size.

## Pinned vectors

The tutorial ships its checks in `tests/stdlib_websocket_tutorial.ltl`. Each
case asserts an exact byte sequence or a field returned for a fixed input, so
the results do not depend on the clock, randomness, or the network.

| Check | Fixed input or property | Expected result |
| --- | --- | --- |
| Handshake | key `dGhlIHNhbXBsZSBub25jZQ==` | `s3pPLMBiTxaQ9kYGzzhZRbK+xOo=` |
| Unmasked text | `81 05 48 65 6c 6c 6f` | `FIN=1`, opcode 1, `"Hello"`, 7 bytes |
| Masked text | `81 85 37 fa 21 3d 7f 9f 4d 51 58` | `FIN=1`, opcode 1, `"Hello"`, 11 bytes |
| Mask round trip | `"Hello"` plus key `37 fa 21 3d` | exact masked RFC byte sequence |
| Ping | `89 05 48 65 6c 6c 6f` | `FIN=1`, opcode 9, `"Hello"`, 7 bytes |
| Fragments | `01 03 48 65 6c` then `80 02 6c 6f` | `FIN=0` text, then `FIN=1` continuation |
| Incomplete input | empty or truncated frame/mask | `nil`, not a partial map |

Run the complete set with:

```sh
python scripts/run_stdlib_tutorial.py websocket tests/stdlib_websocket_tutorial.ltl
```

The output lists each passed check followed by `8 pinned checks passed`.

## What this codec leaves to the caller

Read the module as a compact wire-format helper, not a complete WebSocket
implementation. In particular:

- It performs no network, HTTP, TLS, ping scheduling, or timeout handling.
- `decode_frame` does not validate RSV bits, control-frame length limits,
  UTF-8 in text frames, close codes, or the client/server masking rule. A
  production server should enforce those checks before dispatching a frame.
- It decodes exactly one frame per call and does not reassemble fragments.
- At the revision covered here, `encode_frame`, `encode_masked`, and
  `close_frame` use `/` where integer arithmetic is required in the extended
  length and close-code paths. Under the Python target, payloads of 126 bytes
  or more and `close_frame` can therefore raise a numeric-width error. The
  runnable vectors stay within the seven-bit length range; extending them past
  125 bytes should be part of a follow-up that replaces those divisions with
  integer division.

Those boundaries are useful when choosing where to use the module. For
learning the RFC layout, testing frame parsers, or building a small codec, the
working paths are concise and deterministic. For a full server, validate the
frame before acting on it and put the state machine around the pure codec.

## Where to read next

- [RFC 6455, The WebSocket Protocol](https://www.rfc-editor.org/rfc/rfc6455)
- `stdlib/websocket.ltl` for the implementation
- `examples/stdlib_websocket.ltl` for the complete runnable demonstration
- `tests/stdlib_websocket_tutorial.ltl` for the pinned checks
