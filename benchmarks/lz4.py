"""lz4 shim — Lateralus-friendly wrapper around the lz4.block C module.

Exposes compress()/decompress() with list[int] (byte list) marshalling
so the .ltl combined benchmark can feed it interpreter-built data.
The real lz4 package is loaded by file-path (not by name) to avoid the
module-name shadowing this shim would otherwise cause.
"""
import importlib.machinery as _mach
import importlib.util as _util
import os as _os
import sys as _sys

_me = _sys.modules[__name__]
_here = _os.path.dirname(_os.path.abspath(__file__))
_real_paths = [p for p in _sys.path if p and _os.path.abspath(p) != _here]
_spec = _mach.PathFinder.find_spec("lz4", _real_paths)
_real = _util.module_from_spec(_spec)
_sys.modules["lz4"] = _real
_spec.loader.exec_module(_real)  # loads the real lz4.block submodule too
import lz4.block as _block  # noqa: E402 — sys.modules["lz4.block"] is the real one
_sys.modules["lz4"] = _me


def compress(data):
    """Compress a byte list to an LZ4 block; returns a byte list."""
    if isinstance(data, str):
        data = data.encode()
    return list(_block.compress(bytes(data)))


def decompress(data):
    """Decompress an LZ4 block to a byte list."""
    return list(_block.decompress(bytes(data)))
