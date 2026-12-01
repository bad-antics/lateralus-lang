\"\"\"Simple thesaurus module for the Grugbot standard library.

Provides a minimal static synonym lookup used in documentation tutorials.
The implementation is deliberately lightweight – it does not depend on any
external data files or network access, making it safe for CI and offline
usage.

The public API mirrors the original Lateralus stdlib.grugbot.thesaurus
module:

    lookup(word: str) -> list[str]

The function returns a list of synonyms for *word*. If the word is unknown,
an empty list is returned.

The mapping is intentionally small; it only contains entries required for
the tutorial and basic examples.
\"\"\"

from __future__ import annotations

from typing import List

# Minimal static synonym dictionary.
_SYNONYMS: dict[str, List[str]] = {
    "fast": ["quick", "rapid", "speedy"],
    "quick": ["fast", "swift", "rapid"],
    "happy": ["joyful", "cheerful", "glad"],
    # Add more entries as needed for future tutorials.
}


def lookup(word: str) -> List[str]:
    \"\"\"Return a list of synonyms for *word*.

    The lookup is case‑insensitive; the returned synonyms preserve the
    original casing defined in the static dictionary.

    Args:
        word: The word to look up.

    Returns:
        A list of synonym strings. Returns an empty list if *word* is not
        present in the static dictionary.
    \"\"\"
    # Normalise to lower‑case for lookup while preserving original key case.
    key = word.lower()
    return list(_SYNONYMS.get(key, []))