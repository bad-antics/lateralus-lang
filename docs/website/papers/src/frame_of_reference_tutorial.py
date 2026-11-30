```python
def encode(reference, readings):
    """Encode sensor readings relative to a reference value."""
    deltas = [r - reference for r in readings]
    # Assuming 3-bit encoding (values 0-7)
    encoded = [d for d in deltas]  # Simplified: no actual bit packing
    return encoded

def decode(reference, encoded):
    """Decode sensor readings back to absolute values."""
    deltas = encoded
    # Reconstruct original readings
    readings = [reference + d for d in deltas]
    return readings

# Example with positive reference
sensor_readings = [1000000, 1000003, 1000002, 1000007]
reference = 1000000
encoded = encode(reference, sensor_readings)
decoded = decode(reference, encoded)

assert encoded == [0, 3, 2, 7], "Encoding failed"
assert decoded == sensor_readings, "Round trip failed with positive reference"

# Example with negative reference
reference = -1000000
sensor_readings_neg = [0, 3, 2, 7]
encoded_neg = encode(reference, sensor_readings_neg)
decoded_neg = decode(reference, encoded_neg)

assert encoded_neg == [1000000, 1000003, 1000002, 1000007], "Encoding failed with negative reference"
assert decoded_neg == sensor_readings_neg, "Round trip failed with negative reference"
```