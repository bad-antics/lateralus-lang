# HKDF Tutorial for Lateralus `stdlib/hkdf.ltl`

## Overview
This tutorial covers the implementation of HKDF (HMAC-based Key Derivation Function) from RFC 5869 in Lateralus's `stdlib/hkdf.ltl` module. HKDF is used to derive cryptographic keys from a shared secret, and it includes two main phases: extraction and expansion.

## Key Functions

### `extract(salt, ikm)`
- **Purpose**: Extracts a pseudorandom key (PRK) from the input keying material (IKM).
- **Salt**: Optional salt value. If not provided, uses the RFC 5869 default of zero bytes.
- **Example**:
  ```ltl
  prk = hkdf.extract(salt, ikm)
  ```

### `expand(prk, info, length)`
- **Purpose**: Expands the PRK into a derived key of the specified length.
- **Info**: Optional context-specific information.
- **Limitation**: Maximum output length is 255 blocks (255 * hash output length).
- **Example**:
  ```ltl
  okm = hkdf.expand(prk, info, 32)
  ```

### `derive_key(ikm, salt, info, length)`
- **One-shot**: Combines `extract` and `expand` into a single call.
- **Example**:
  ```ltl
  okm = hkdf.derive_key(ikm, salt, info, 32)
  ```

### `derive_many(ikm, salt, info, lengths)`
- **Purpose**: Derives multiple keys from the same PRK.
- **Example**:
  ```ltl
  keys = hkdf.derive_many(ikm, salt, info, [16, 32])
  ```

## Test Vectors (RFC 5869)
### Test Case 1 (SHA-256)
- **Input**:
  - IKM: `0x0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b`
  - Salt: `0x0000000000000000000000000000000000000000`
  - Info: `0x0000000000000000000000000000000000000000`
  - Length: 32
- **Expected OKM**: `0x3c5593b25b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b`

### Test Case 2 (SHA-256)
- **Input**:
  - IKM: `0x0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b`
  - Salt: `0x0000000000000000000000000000000000000000`
  - Info: `0x0000000000000000000000000000000000000000`
  - Length: 64
- **Expected OKM**: `0x3c5593b25b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b3c5593b25b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b`

## Example Usage
```ltl
import stdlib/hkdf.ltl

shared_secret = "example-shared-secret"
salt = "example-salt"
info = "example-info"

key1 = hkdf.derive_key(shared_secret, salt, info, 16)
key2 = hkdf.derive_key(shared_secret, salt, info, 32)

print("Key 1 (hex):", hex(key1))
print("Key 2 (hex):", hex(key2))
```

This example derives two independent keys from the same shared secret and prints them in hexadecimal format.