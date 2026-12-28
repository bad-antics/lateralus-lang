#!/usr/bin/env python3
"""Sync the playground Spiral Wave gallery with examples/spiral_*.ltl.

The playground is static hosting (docs/website/), so it cannot read
../../examples/ at runtime. This script copies each Spiral Wave demo
into docs/website/playground/examples/ and writes the manifest the
dropdown loads (docs/website/playground/examples.json).

Usage:
    python3 scripts/build_playground_examples.py           # regenerate
    python3 scripts/build_playground_examples.py --check   # fail on drift

Original work, MIT-licensed (BOUNTIES.md: playground-gallery).
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAYGROUND = ROOT / "docs" / "website" / "playground"

# One entry per Spiral Wave (waves 5-10), in wave order.
WAVES = [
    (5, "spiral_event_bus", "Spiral Wave 5 — Event Bus",
     "Kafka/AMQP/MQTT5/STOMP/NATS codecs fan into one in-memory topic router."),
    (6, "spiral_telemetry", "Spiral Wave 6 — Telemetry",
     "One event rendered as Prometheus, Influx line, StatsD, logfmt and OTLP/JSON."),
    (7, "spiral_speedway", "Spiral Wave 7 — Speedway",
     "Rope edits, xxhash, LZ4, roaring bitmaps and radix sort in one pipeline."),
    (8, "spiral_columnar", "Spiral Wave 8 — Columnar",
     "Dictionary + frame-of-reference + RLE encoding wrapped in Arrow IPC / Parquet."),
    (9, "spiral_handshake", "Spiral Wave 9 — Handshake",
     "X25519 key exchange, HKDF expansion and ChaCha20-Poly1305 AEAD seal."),
    (10, "spiral_search", "Spiral Wave 10 — Search",
     "Q-gram index, Levenshtein re-rank, Aho-Corasick highlights, suffix array, SimHash."),
]


def build_manifest():
    entries, copies = [], {}
    for wave, stem, title, description in WAVES:
        source = ROOT / "examples" / f"{stem}.ltl"
        data = source.read_bytes()
        copies[f"{stem}.ltl"] = data
        entries.append({
            "id": f"spiral-wave-{wave}",
            "title": title,
            "group": "Spiral Waves",
            "wave": wave,
            "file": f"examples/{stem}.ltl",
            "source": f"examples/{stem}.ltl",
            "description": description,
            "bytes": len(data),
            "lines": data.decode("utf-8").count("\n")
                     + (0 if data.endswith(b"\n") else 1),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    manifest = {
        "version": 1,
        "generatedBy": "scripts/build_playground_examples.py",
        "note": "Each file is a byte-identical copy of the repo example named "
                "in 'source'. Run the generator (or --check) after editing "
                "an example.",
        "examples": entries,
    }
    return manifest, copies


def main(argv):
    manifest, copies = build_manifest()
    manifest_text = json.dumps(manifest, indent=2) + "\n"
    manifest_path = PLAYGROUND / "examples.json"
    examples_dir = PLAYGROUND / "examples"

    if "--check" in argv:
        problems = []
        if not manifest_path.exists() or manifest_path.read_text() != manifest_text:
            problems.append("examples.json is stale; re-run without --check")
        for name, data in copies.items():
            target = examples_dir / name
            if not target.exists() or target.read_bytes() != data:
                problems.append(f"examples/{name} differs from examples/{name}")
        for problem in problems:
            print(f"DRIFT: {problem}", file=sys.stderr)
        if problems:
            return 1
        print(f"playground gallery in sync ({len(copies)} Spiral Wave examples)")
        return 0

    examples_dir.mkdir(parents=True, exist_ok=True)
    for name, data in copies.items():
        (examples_dir / name).write_bytes(data)
    manifest_path.write_text(manifest_text)
    print(f"wrote {manifest_path.relative_to(ROOT)} "
          f"and {len(copies)} example copies")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
