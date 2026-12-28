"""Playground gallery wiring (BOUNTIES.md: playground-gallery, $200).

The dropdown in docs/website/playground/ must offer the existing basics
plus one entry per Spiral Wave (5-10), each loading the full
examples/spiral_*.ltl source ready to run.
"""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAYGROUND = ROOT / "docs" / "website" / "playground"

BASICS = [
    "hello", "pipeline", "pattern", "async", "struct", "functional",
    "error", "webserver", "generics", "closures", "modules", "iterators",
    "cli", "gameloop", "channels", "macros", "effects", "decorators",
    "comptime",
]
WAVES = {
    5: "spiral_event_bus", 6: "spiral_telemetry", 7: "spiral_speedway",
    8: "spiral_columnar", 9: "spiral_handshake", 10: "spiral_search",
}


def manifest():
    return json.loads((PLAYGROUND / "examples.json").read_text())


def html():
    return (PLAYGROUND / "index.html").read_text()


def test_one_entry_per_spiral_wave_5_to_10():
    entries = manifest()["examples"]
    assert [e["wave"] for e in entries] == [5, 6, 7, 8, 9, 10]
    assert [e["id"] for e in entries] == [f"spiral-wave-{w}" for w in WAVES]
    assert len({e["id"] for e in entries}) == len(entries)


def test_each_entry_is_full_source_byte_identical_to_example():
    for entry in manifest()["examples"]:
        stem = WAVES[entry["wave"]]
        assert entry["source"] == f"examples/{stem}.ltl"
        assert entry["file"] == f"examples/{stem}.ltl"
        served = (PLAYGROUND / entry["file"]).read_bytes()
        original = (ROOT / entry["source"]).read_bytes()
        assert served == original
        assert entry["bytes"] == len(original)
        assert entry["sha256"] == hashlib.sha256(original).hexdigest()
        text = served.decode("utf-8")
        assert "fn main()" in text and text.rstrip().endswith("main()")


def test_existing_basics_still_in_dropdown_and_examples():
    page = html()
    for name in BASICS:
        assert f'<option value="{name}">' in page, name
        assert re.search(rf"(?m)^{name}: `", page), name


def test_dropdown_has_grouped_gallery_wiring():
    page = html()
    assert '<optgroup label="Basics"' in page
    assert '<optgroup label="Spiral Waves" id="spiralExamples">' in page
    assert "fetch('examples.json')" in page
    assert "loadGalleryManifest()" in page
    assert "fetch(entry.file)" in page
    # Failure of the gallery must not break the basics.
    assert "Spiral examples unavailable" in page


def test_generator_check_passes():
    result = subprocess.run(
        [sys.executable, "scripts/build_playground_examples.py", "--check"],
        cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
