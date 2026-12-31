"""chacha20 shim — Lateralus-friendly wrapper around pycryptodome's ChaCha20.

The `chacha20` PyPI wheel (1.1.1) ships no module files at all, so this
module is the working stand-in: the same RFC 8439 primitive, backed by the
OpenSSL C implementation via pycryptodome.

NOTE: pycryptodome hard-codes the initial block counter to 0, so the
benchmark uses counter=0 in every backend (lateralus, python, node) to
keep the outputs identical.
"""
from Crypto.Cipher import ChaCha20 as _ChaCha20


def encrypt(key, nonce, counter, data):
    """ChaCha20 (RFC 8439) keystream XOR; returns a byte list.

    `counter` must be 0 (pycryptodome keeps the initial counter fixed).
    """
    if counter != 0:
        raise NotImplementedError("pycryptodome ChaCha20 is fixed at counter=0")
    if isinstance(data, str):
        data = data.encode()
    c = _ChaCha20.new(key=bytes(key), nonce=bytes(nonce))
    return list(c.encrypt(bytes(data)))


def decrypt(key, nonce, counter, data):
    """Decrypt is the same XOR operation; returns a byte list."""
    return encrypt(key, nonce, counter, data)
