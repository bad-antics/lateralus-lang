import pytest
from lateralus_lang.roaring import RoaringBitmap

def test_roaring_bitmap_boundary():
    roaring = RoaringBitmap()
    # Add values spanning the 16‑bit boundary
    roaring.add(65535)
    roaring.add(65536)
    # Duplicate should not affect size
    roaring.add(65535)

    # Membership checks
    assert roaring.contains(65535) is True
    assert roaring.contains(65536) is True
    assert roaring.contains(65534) is False
    assert roaring.contains(65537) is False

    # Size verification (should be 2 unique values)
    assert roaring.size() == 2