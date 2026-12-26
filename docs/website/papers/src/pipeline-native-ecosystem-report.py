#!/usr/bin/env python3
"""Render 'The Pipeline-Native Ecosystem Report 2026' to PDF."""
from pathlib import Path

from _lateralus_template import render_paper

OUT = Path(__file__).resolve().parents[1] / "pdf" / "pipeline-native-ecosystem-report.pdf"

TITLE = "The Pipeline-Native Ecosystem Report"
SUBTITLE = "State of Lateralus &mdash; April 2026"
META = "bad-antics &middot; April 2026 &middot; Lateralus Language Foundation"
ABSTRACT = (
    "Lateralus's first anniversary finds the project at an inflection point: the compiler is "
    "stable, the toolchain is unified, the operating system is booting, and the public repository "
    "corpus has crossed the 77-project mark on the way to Linguist acceptance. This report sets "
    "out the full 2026 Q1/Q2 state of the project across five axes &mdash; language, runtime, "
    "tooling, OS, and community &mdash; and names the priorities for the next four quarters. "
    "It is intended as the annual-report-style document that new contributors, potential sponsors, "
    "and press contacts can read in fifteen minutes to understand where the project stands."
)

SECTIONS = [
    ("1. The Year in One Paragraph", [
        "Lateralus went from a design sketch in January 2025 to a shipping 1.5 release in April 2026. Along the way it picked up a full compiler (VM plus C and WASM backends), a self-hostable standard library, a complete editor integration (LSP, DAP, VS Code extension), a published paper corpus of 58 documents, a 77-repo public-GitHub footprint, and a companion operating system (LateralusOS) that boots to a graphical desktop on both QEMU and bare metal. Each of these is covered in detail below.",
    ]),
    ("2. Language", [
        "The language specification at 1.5 comprises:",
        ("list", [
            "<b>Expressions</b>: arithmetic, comparison, boolean, string interpolation, ternary, pipe, pipe-assign, spread.",
            "<b>Types</b>: int, float, bool, str, list[T], map[K,V], records with row polymorphism, function types, <code>Option</code>, <code>Result</code>, gradual <code>any</code>.",
            "<b>Declarations</b>: <code>let</code>, <code>let mut</code>, <code>const</code>, <code>fn</code>, <code>struct</code>, <code>enum</code>, <code>trait</code>, <code>impl</code>, <code>type</code> alias.",
            "<b>Control</b>: <code>if/else</code>, <code>match</code> with guards and patterns, <code>for in</code>, <code>while</code>, <code>guard else</code>, <code>where</code>.",
            "<b>Modules</b>: <code>import</code>, <code>from ... import</code>, <code>pub</code>, <code>module</code>.",
            "<b>Concurrency</b>: <code>async</code>/<code>await</code>, channels, <code>measure</code>/<code>probe</code>/<code>emit</code> observability blocks.",
            "<b>FFI</b>: <code>@foreign(\"c\")</code>, <code>@foreign(\"python\")</code>, <code>@foreign(\"wasm\")</code>.",
        ]),
        "The grammar fits in 420 lines of EBNF (see <code>docs/grammar.ebnf</code>).",
    ]),
]

if __name__ == "__main__":
    render_paper(
        out_path=str(OUT),
        title=TITLE,
        subtitle=SUBTITLE,
        meta=META,
        abstract=ABSTRACT,
        sections=SECTIONS,
    )