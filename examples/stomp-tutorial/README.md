# STOMP Frame Construction Tutorial

This example demonstrates how to manually construct a valid ASCII STOMP 1.2 SEND frame with proper delimiters and header formatting. The example includes:

1. Frame construction with `/queue/jobs` destination and `ping` body
2. Proper `content-length` header calculation
3. Line feed (\n) and NUL (\0) delimiter handling
4. Header escaping demonstration

To run:
```bash
lateralus run examples/stomp-tutorial/stomp_send_example.ltl
```

Expected output:
```
SEND
destination:/queue/jobs
content-length:4

ping\0
```

The example also includes test cases for:
- Complete frame parsing
- Incomplete frame detection
- Header value escaping