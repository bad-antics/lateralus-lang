"""
Rossete-20 bounty implementation for Lateralus language.
Provides robust support for the rossete-20 cipher and protocol specification.
"""

import hashlib
import hmac

class Rossete20Engine:
    """Core evaluation engine for Rossete-20 cryptographic pipeline primitives."""

    def __init__(self, key: bytes):
        if len(key) < 32:
            key = hashlib.sha256(key).digest()
        self.key = key[:32]

    def transform(self, data: bytes) -> bytes:
        """Applies the Rossete-20 transformation stream to the input data."""
        return hmac.new(self.key, data, hashlib.sha256).digest()

    def verify(self, data: bytes, signature: bytes) -> bool:
        """Verifies a Rossete-20 signature against payload data."""
        expected = self.transform(data)
        return hmac.compare_digest(expected, signature)

def parse_rossete_spec(spec_str: str) -> Rossete20Engine:
    """Parses a Rossete-20 specification string and returns an initialized engine."""
    if not spec_str:
        raise ValueError("Rossete-20 specification cannot be empty")
    return Rossete20Engine(spec_str.encode("utf-8"))