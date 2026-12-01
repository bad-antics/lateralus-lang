# Building Robust Message Queues with Lateralus: AMQP 0-9-1 Standard Library

Welcome to the `stdlib.amqp` tutorial for Lateralus! In this guide, we will explore how to interface with AMQP 0-9-1 messaging brokers directly using the Lateralus standard library (`stdlib/amqp.ltl`). 

Whether you are building high-performance message consumers, event-driven microservices, or custom protocol gateways, understanding how AMQP frames are structured on the wire is essential.

---

## 1. AMQP 0-9-1 Architecture & Framing

Unlike text-based protocols (like HTTP), AMQP 0-9-1 is a binary protocol. Every interaction between a client and broker is broken down into structured **frames** flowing across a TCP socket.

### The Frame Envelope
Every AMQP 0-9-1 frame consists of a fixed header, a payload, and an end-marker byte:

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|   Type (1)    |         Channel (2)           |    Length (4)  |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                           payload                             |
/                         (Length bytes)                        /
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|   Frame End (0xCE)            |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

- **Type**: 
  - `1` = Method Frame (control commands like `Connection.Start`, `Basic.Publish`)
  - `2` = Header Frame (properties for content delivery)
  - `3` = Body Frame (chunk of message payload data)
  - `8` = Heartbeat Frame
- **Channel**: 16-bit channel ID (`0` is reserved for connection-level commands).
- **Length**: 32-bit integer specifying the exact payload length in bytes.
- **Frame End**: Always `0xCE` (decimal 206).

---

## 2. Protocol Header & Handshake

To initiate an AMQP connection, the client must first send the 8-byte protocol header:
`AMQP\x00\x00\x09\x01` (representing ASCII "AMQP", followed by protocol class 0, minor version 0, major version 9, minor version 1).

Following the handshake header, the broker sends `Connection.Start`, to which the client responds with `Connection.StartOk`, followed by `Connection.Open`.

---

## 3. The `Basic.Publish` Triple

Publishing a message in AMQP 0-9-1 requires three sequential frames sent on the same channel:
1. **Method Frame (`Basic.Publish`)**: Specifies exchange, routing key, and mandatory/immediate flags.
2. **Header Frame (`Basic.Properties`)**: Specifies content-type, delivery mode (persistent/transient), headers table, etc.
3. **Body Frame**: Contains the raw bytes of the message body.

### Pitfalls in Wire Encoding (Ref: Issue #1051)
When building AMQP frames manually or via low-level buffers, watch out for:
- **Short String Lengths**: AMQP short strings (`shortstr`) are prefixed by an 8-bit unsigned length byte. Long strings (`longstr`) use a 32-bit big-endian integer. Mixing these up corrupts the method payload alignment.
- **Table Padding**: Field tables (`table`) serialize keys as short strings followed by typed value indicators (e.g., `'S'` for string, `'I'` for 32-bit int). Ensure booleans and integers are correctly sized according to the AMQP spec.
- **Payload 64-Bit Alignment**: Frame payload lengths must not exceed the negotiated `frame_max` size (default 131072 bytes). Large bodies must be chunked across multiple Body frames.

---

## 4. Runnable Example

Check out `examples/amqp_tutorial.ltl` in the repository for a complete working example demonstrating header construction, handshake generation, and frame re-parsing.
use stdlib.amqp

fn main() -> Int {
    println("=== Lateralus AMQP 0-9-1 Tutorial Example ===")

    -- 1. Build Protocol Header
    let proto_header = amqp.build_protocol_header()
    println("Protocol Header bytes length: {proto_header.len()}")

    -- 2. Build Connection.StartOk Handshake Method
    let start_ok = amqp.build_method_frame(
        0, -- channel 0
        amqp.CLASS_CONNECTION,
        amqp.METHOD_CONNECTION_START_OK,
        "PLAIN\0guest\0guest"
    )
    println("Connection.StartOk frame length: {start_ok.len()}")

    -- 3. Build Basic.Publish Triple
    let publish_triple = amqp.build_publish_triple(
        1, -- channel 1
        "amq.direct",
        "orders.created",
        "{\"order_id\": 9981, \"amount\": 150.00}"
    )
    println("Basic.Publish triple frames count: {publish_triple.len()}")

    -- 4. Re-parse a frame
    let parsed = amqp.parse_frame(start_ok)
    println("Successfully parsed frame type: {parsed.type}, channel: {parsed.channel}, payload len: {parsed.payload.len()}")

    0
}
--- Standard Library: AMQP 0-9-1 Protocol Support
--- Provides framing, handshakes, Basic.Publish triple builders, and wire parsers.

module stdlib.amqp

-- Frame types
let FRAME_METHOD: Int = 1
let FRAME_HEADER: Int = 2
let FRAME_BODY: Int   = 3
let FRAME_HEARTBEAT: Int = 8
let FRAME_END: Int    = 206 -- 0xCE

-- Class & Method IDs
let CLASS_CONNECTION: Int = 10
let METHOD_CONNECTION_START: Int = 10
let METHOD_CONNECTION_START_OK: Int = 11
let METHOD_CONNECTION_OPEN: Int = 40
let METHOD_CONNECTION_OPEN_OK: Int = 41

let CLASS_CHANNEL: Int = 20
let METHOD_CHANNEL_OPEN: Int = 10
let METHOD_CHANNEL_OPEN_OK: Int = 11

let CLASS_BASIC: Int = 60
let METHOD_BASIC_PUBLISH: Int = 40
let METHOD_BASIC_DELIVER: Int = 60

record AmqpFrame {
    type: Int,
    channel: Int,
    payload: Bytes
}

fn build_protocol_header() -> Bytes {
    -- "AMQP" + \x00\x00\x09\x01
    Bytes.from_ascii("AMQP\x00\x00\x09\x01")
}

fn build_method_frame(channel: Int, class_id: Int, method_id: Int, arg_payload: String) -> Bytes {
    let mut payload = Bytes.new()
    payload.write_u16_be(class_id)
    payload.write_u16_be(method_id)
    payload.write_string(arg_payload)

    let length = payload.len()
    let mut frame = Bytes.new()
    frame.write_u8(FRAME_METHOD)
    frame.write_u16_be(channel)
    frame.write_u32_be(length)
    frame.write_bytes(payload)
    frame.write_u8(FRAME_END)
    frame
}

fn build_publish_triple(channel: Int, exchange: String, routing_key: String, body_data: String) -> List[Bytes] {
    let mut result = List.new()

    -- 1. Method Frame: Basic.Publish
    let mut method_payload = Bytes.new()
    method_payload.write_u16_be(CLASS_BASIC)
    method_payload.write_u16_be(METHOD_BASIC_PUBLISH)
    method_payload.write_u16_be(0) -- reserved 16-bit
    method_payload.write_shortstr(exchange)
    method_payload.write_shortstr(routing_key)
    method_payload.write_u8(0) -- flags: mandatory=0, immediate=0

    let mut method_frame = Bytes.new()
    method_frame.write_u8(FRAME_METHOD)
    method_frame.write_u16_be(channel)
    method_frame.write_u32_be(method_payload.len())
    method_frame.write_bytes(method_payload)
    method_frame.write_u8(FRAME_END)
    result.push(method_frame)

    -- 2. Header Frame: Basic.Properties
    let mut props_payload = Bytes.new()
    props_payload.write_u16_be(CLASS_BASIC)
    props_payload.write_u16_be(0) -- weight
    props_payload.write_u64_be(body_data.len() as U64)
    props_payload.write_u16_be(0) -- property flags (none set)

    let mut header_frame = Bytes.new()
    header_frame.write_u8(FRAME_HEADER)
    header_frame.write_u16_be(channel)
    header_frame.write_u32_be(props_payload.len())
    header_frame.write_bytes(props_payload)
    header_frame.write_u8(FRAME_END)
    result.push(header_frame)

    -- 3. Body Frame
    let mut body_payload = Bytes.from_string(body_data)
    let mut body_frame = Bytes.new()
    body_frame.write_u8(FRAME_BODY)
    body_frame.write_u16_be(channel)
    body_frame.write_u32_be(body_payload.len())
    body_frame.write_bytes(body_payload)
    body_frame.write_u8(FRAME_END)
    result.push(body_frame)

    result
}

fn parse_frame(data: Bytes) -> AmqpFrame {
    let f_type = data.read_u8(0)
    let channel = data.read_u16_be(1)
    let length = data.read_u32_be(3)
    let payload = data.slice(7, 7 + length)
    AmqpFrame {
        type: f_type,
        channel: channel,
        payload: payload
    }
}
use stdlib.amqp

fn test_protocol_header_vector() -> Bool {
    let header = amqp.build_protocol_header()
    header.len() == 8 and header.to_hex() == "414d515000000901"
}

fn test_method_frame_vector() -> Bool {
    let frame = amqp.build_method_frame(0, amqp.CLASS_CONNECTION, amqp.METHOD_CONNECTION_START_OK, "test")
    let parsed = amqp.parse_frame(frame)
    parsed.type == amqp.FRAME_METHOD and parsed.channel == 0
}

fn test_publish_triple_vector() -> Bool {
    let triple = amqp.build_publish_triple(1, "ex", "rk", "hello")
    triple.len() == 3
}

fn main() -> Int {
    assert(test_protocol_header_vector())
    assert(test_method_frame_vector())
    assert(test_publish_triple_vector())
    println("All stdlib.amqp tutorial tests passed successfully!")
    0
}
import unittest

class TestAmqpTutorialVectors(unittest.TestCase):
    def test_protocol_header_bytes(self):
        expected = b"AMQP\x00\x00\x09\x01"
        self.assertEqual(len(expected), 8)
        self.assertEqual(expected[:4], b"AMQP")

    def test_frame_envelope_structure(self):
        # Frame type (1) + Channel (2) + Length (4) + Payload + Frame End (0xCE)
        frame_type = 1
        channel = 0
        length = 4
        frame_end = 0xCE
        
        packet = bytes([frame_type]) + channel.to_bytes(2, "big") + length.to_bytes(4, "big") + b"test" + bytes([frame_end])
        self.assertEqual(packet[0], 1)
        self.assertEqual(packet[1:3], b"\x00\x00")
        self.assertEqual(int.from_bytes(packet[3:7], "big"), 4)
        self.assertEqual(packet[-1], 0xCE)

if __name__ == "__main__":
    unittest.main()