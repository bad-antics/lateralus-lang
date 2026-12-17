"""Tests for the Spiral Wave gallery in docs/website/playground/index.html."""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLAYGROUND = ROOT / "docs" / "website" / "playground" / "index.html"

# Wave -> source example file, per BOUNTIES.md ("one entry per Spiral Wave
# (currently waves 5-10), each the full examples/spiral_*.ltl source").
WAVE_EXAMPLES = {
    "spiral5": "spiral_event_bus.ltl",
    "spiral6": "spiral_telemetry.ltl",
    "spiral7": "spiral_speedway.ltl",
    "spiral8": "spiral_columnar.ltl",
    "spiral9": "spiral_handshake.ltl",
    "spiral10": "spiral_search.ltl",
}


def _read_examples_object() -> dict[str, str]:
    html = PLAYGROUND.read_text()
    body = re.search(r"const EXAMPLES = \{\n(.*?)\n\};\n", html, re.S).group(1)
    # Content between the backticks may itself contain escaped backticks
    # (\`), so match "any escaped char, or any non-backtick char" rather
    # than a naive non-greedy ".*?" that would stop too early.
    raw = dict(re.findall(r"(\w+):\s*`((?:\\.|[^`])*)`,", body, re.S))
    # Undo the escaping needed to embed source as a JS template literal.
    return {
        key: src.replace("\\`", "`").replace("\\${", "${").replace("\\\\", "\\")
        for key, src in raw.items()
    }


def test_gallery_options_present_for_each_wave():
    html = PLAYGROUND.read_text()
    for key in WAVE_EXAMPLES:
        assert re.search(rf'<option value="{key}">', html), f"missing <option> for {key}"


def test_gallery_examples_match_wave_source_files():
    examples = _read_examples_object()
    for key, filename in WAVE_EXAMPLES.items():
        assert key in examples, f"EXAMPLES is missing entry {key!r}"
        expected = (ROOT / "examples" / filename).read_text()
        assert examples[key] == expected, (
            f"EXAMPLES[{key!r}] does not match examples/{filename} verbatim"
        )


def test_existing_basic_examples_are_untouched():
    examples = _read_examples_object()
    for key in ("hello", "effects", "decorators", "comptime"):
        assert key in examples, f"pre-existing basic example {key!r} was removed"
