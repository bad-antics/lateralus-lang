"""xxhash shim — Lateralus-friendly wrapper around the canonical XXH64 C module.

The .ltl combined benchmark imports `xxhash` and calls `xxh64(data, seed)`
with data as a list[int]. This module marshals list[int] <-> bytes and
delegates to the real xxhash extension (loaded by file-path, not by name,
to avoid the module-name shadowing).
"""
import importlib.machinery as _mach
import importlib.util as _util
import os as _os
import sys as _sys

_me = _sys.modules[__name__]
_here = _os.path.dirname(_os.path.abspath(__file__))
_real_paths = [p for p in _sys.path if p and _os.path.abspath(p) != _here]
_spec = _mach.PathFinder.find_spec("xxhash", _real_paths)
_xxhash = _util.module_from_spec(_spec)
_sys.modules["xxhash"] = _xxhash  # parent must be registered for its relative imports
_spec.loader.exec_module(_xxhash)
_sys.modules["xxhash"] = _me


def xxh64(data, seed=0):
    """Canonical XXH64 digest (int) of a byte list / str / bytes."""
    if isinstance(data, str):
        data = data.encode()
    return _xxhash.xxh64(bytes(data), seed).intdigest()
