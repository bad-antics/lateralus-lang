\"\"\"Tests for the stdlib.grugbot.thesaurus module.

The tutorial expects that looking up synonyms for \"fast\" yields at least
the words \"quick\" and \"rapid\". This test validates that behaviour.
\"\"\"

from stdlib.grugbot.thesaurus import lookup


def test_lookup_fast_contains_quick_and_rapid():
    synonyms = lookup("fast")
    # The order is not important for the tutorial; we just need the items.
    assert "quick" in synonyms
    assert "rapid" in synonyms
    # Ensure no unexpected extra entries for this minimal dictionary.
    assert set(synonyms) == {"quick", "rapid", "speedy"}