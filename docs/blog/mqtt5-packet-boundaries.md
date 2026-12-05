# Reading two MQTT 5 packets from one buffer

An MQTT client can receive a PUBLISH and a PINGRESP from its broker in a single
TCP read. If the client advances its cursor by the payload length, it starts the
next parse inside the first packet.
The `stdlib/mqtt5.ltl` parser gives you two lengths. `remaining` counts the
variable header and payload. `consumed` additionally counts the first byte and
the bytes used to encode Remaining Length.

## Follow the bytes

In this example, the broker sends the ASCII digit `7` on the topic `lab`, then
answers a PINGREQ with a PINGRESP. Both outgoing packets arrive in the client's
receive buffer. QoS 0 has no packet identifier. MQTT 5 still includes a property
length field when there are no properties.

| Bytes (hex) | Meaning |
| --- | --- |
| `30 07` | PUBLISH, QoS 0, followed by seven body bytes |
| `00 03 6C 61 62` | Topic length 3 followed by the three UTF-8 bytes for `lab` |
| `00 37` | Zero property bytes followed by the one-byte application payload |
| `D0 00` | PINGRESP, with an empty body |

Build the topic from its bytes with `enc_binary`, which adds the same two-byte
length prefix used for an MQTT UTF-8 string. The bytes in this example are
already valid UTF-8. `props_block([])` adds the zero-length property field.

```ltl
let variable_header = enc_binary([108, 97, 98]) + props_block([])
let incoming = build_packet(pkt_publish(), 0, variable_header, [55]) + pingresp()
let first = parse_packet(incoming, 0)
let second = parse_packet(incoming, first["consumed"])
```

The first packet consumes nine bytes, so `second` starts at offset 9 and
consumes the remaining two bytes. For a cursor that starts at a nonzero offset,
add `consumed` to that offset. The parser returns a relative byte count.

## Cross the one-byte length boundary

With the same six-byte variable header, a 121-byte payload gives Remaining Length
127, encoded as `7F`. The full packet is 129 bytes. A 122-byte payload gives
Remaining Length 128, encoded as `80 01`. Its full packet is 131 bytes. Growing
the payload by one byte grows the entire packet by two at this boundary.
See the [MQTT 5.0 fixed header and variable byte integer definitions](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html).

## Run the example

From a checkout with the project and its development dependencies installed, run
the following command. It compiles the actual stdlib module together with the
[example](../../examples/mqtt5_packet_boundaries.ltl), executes it, and checks
the hexadecimal vectors above. Joining the source files makes the module's
functions available to the current Python backend.

```sh
python -m pytest tests/test_mqtt5_packet_boundaries.py -q
```

The example prints `[9, 2]` for the two adjacent packets, then `[129, 131]` for
the two length-boundary packets. It runs offline and uses complete packets.
