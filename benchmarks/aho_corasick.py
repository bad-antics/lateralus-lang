"""aho_corasick shim — Lateralus-friendly wrapper around pyahocorasick.

pyahocorasick imports as `ahocorasick`; this module provides the
`aho_corasick` name and a count_matches() convenience that mirrors the
semantics of the stdlib aho_corasick.ltl `find_all` (every (pattern,
end-position) pair, overlapping matches included).
"""
import ahocorasick as _ac  # real pyahocorasick module


def count_matches(patterns, data):
    """Total number of (pattern, end-position) matches of `patterns` in `data`.

    patterns: list of str; data: byte list / str. (This pyahocorasick build
    only accepts str, so byte lists are decoded latin-1 — every byte maps
    1:1 to a code point, which keeps the counts identical to the .ltl side.)
    """
    if isinstance(data, list):
        data = bytes(data).decode("latin1")
    elif isinstance(data, bytes):
        data = data.decode("latin1")
    auto = _ac.Automaton()
    for i, p in enumerate(patterns):
        if isinstance(p, list):
            p = bytes(p).decode("latin1")
        elif isinstance(p, bytes):
            p = p.decode("latin1")
        auto.add_word(p, i)
    auto.make_automaton()
    return sum(1 for _ in auto.iter(data))
