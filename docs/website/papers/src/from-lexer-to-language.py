#!/usr/bin/env python3
"""Render 'From Lexer to Language: Building the Lateralus Compiler Front-End' in canonical style."""
from pathlib import Path
from _lateralus_template import render_paper

OUT = Path(__file__).resolve().parents[1] / "pdf" / "from-lexer-to-language.pdf"

render_paper(
    out_path=str(OUT),
    title="From Lexer to Language",
    subtitle="Building the Lateralus compiler front-end: lexer, parser, name resolver, and type checker",
    meta="bad-antics &middot; October 2024 &middot; Lateralus Language Research",
    abstract=(
        "The Lateralus compiler front-end transforms source text into a fully type-checked "
        "intermediate representation in four stages: lexing, parsing, name resolution, and "
        "type inference. Each stage is implemented as a Lateralus pipeline stage, making "
        "the compiler a demonstration of its own language. This paper describes each stage's "
        "design, the data structures it produces, the errors it can report, and the "
        "performance characteristics that allow the compiler to process 100,000 lines per "
        "second on a single core."
    ),
    sections=[
        ("1. Overview of the Front-End Pipeline", [
            "The compiler front-end is itself a pipeline:",
            ("code",
             "source_text: &str\n"
             "    |>  lex                // &str -> Vec<Token>\n"
             "    |?> parse              // Vec<Token> -> Ast\n"
             "    |?> resolve_names      // Ast -> NamedAst\n"
             "    |?> infer_types        // NamedAst -> TypedAst\n"
             "    |?> check_pipelines    // TypedAst -> TypedAst (pipeline variant check)\n"
             "    |>  lower_to_ir        // TypedAst -> Ir"),
            "Each stage is a pure function except for name resolution, which reads "
            "the module import graph. Errors from any stage are collected and reported "
            "together at the end of the failed stage; subsequent stages do not run "
            "on a failed input.",
        ]),
        ("2. Lexer: Token Stream Production", [
            "The lexer is a hand-written DFA operating on a byte slice. It produces "
            "a flat <code>Vec&lt;Token&gt;</code> where each token carries: kind, "
            "start byte offset, end byte offset, and (for string and numeric literals) "
            "a pre-computed value.",
            ("code",
             "struct Token {\n"
             "    kind:  TokenKind,\n"
             "    start: u32,\n"
             "    end:   u32,\n"
             "}"),
            "Source locations are stored as byte offsets, not line/column pairs. "
            "Line/column is computed on demand from the offset using a precomputed "
            "newline index. This saves memory (2 × u32 vs 4 × u32) and avoids "
            "redundant computation for tokens whose location is never reported "
            "in an error message.",
            "Throughput: 180 MB/s on typical Lateralus source fi",
        ]),
    ],
)