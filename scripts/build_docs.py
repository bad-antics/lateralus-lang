#!/usr/bin/env python3
"""
LATERALUS Documentation Generator

Compiles all .ltlml documentation files to HTML.
Generates a documentation site in docs/_build/.

Usage:
    python scripts/build_docs.py [--output DIR] [--watch]
"""
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def build_docs(output_dir: Path = None):
    """Build all documentation files."""
    if output_dir is None:
        output_dir = PROJECT_ROOT / "docs" / "_build"

    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        from lateralus_lang.markup import render_ltlml
    except ImportError:
        print("Error: lateralus_lang not installed. Run: pip install -e .")
        sys.exit(1)

    docs_dir = PROJECT_ROOT / "docs"
    ltlml_files = list(docs_dir.rglob("*.ltlml"))

    if not ltlml_files:
        print("No .ltlml files found in docs/")
        return

    print("  Building LATERALUS Documentation")
    print(f"  {'='*50}")
    print(f"  Source: {docs_dir}")
    print(f"  Output: {output_dir}")
    print(f"  Files:  {len(ltlml_files)}")
    print()

    success = 0
    failed = 0

    for ltlml_file in sorted(ltlml_files):
        rel = ltlml_file.relative_to(docs_dir)
        html_file = output_dir / rel.with_suffix(".html")
        html_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            source = ltlml_file.read_text(encoding="utf-8")

            # If file is in polyglot HTML format, extract the LTLML source
            if source.strip().startswith('<!DOCTYPE'):
                import re as _re2
                m = _re2.search(
                    r'<script[^>]*type="text/ltlml"[^>]*>(.*?)</script>',
                    source, _re2.DOTALL
                )
                if m:
                    source = m.group(1).strip()

            full_html = render_ltlml(source)

            # Compute relative path prefix from the current html file's parent directory to output_dir
            try:
                rel_prefix = Path(os.path.relpath(output_dir, html_file.parent)).as_posix()
                if rel_prefix == ".":
                    rel_prefix = ""
                else:
                    rel_prefix += "/"
            except Exception:
                rel_prefix = ""
            import os

            # Inject nav bar after <body...>
            nav_html = (
                f'\n<nav style="margin-bottom:2rem;padding:1rem;'
                'background:#16213e;border-radius:8px">'
                f'<a href="{rel_prefix}index.html" style="margin-right:1rem;color:#e94560;'
                'text-decoration:none">Home</a>'
                f'<a href="{rel_prefix}tutorial.html" style="margin-right:1rem;color:#e94560;'
                'text-decoration:none">Tutorial</a>'
                f'<a href="{rel_prefix}language-spec.html" style="margin-right:1rem;color:#e94560;'
                'text-decoration:none">Spec</a>'
                f'<a href="{rel_prefix}architecture.html" style="margin-right:1rem;color:#e94560;'
                'text-decoration:none">Architecture</a>'
                f'<a href="{rel_prefix}quick-reference.html" style="color:#e94560;'
                'text-decoration:none">Reference</a>'
                '</nav>\n'
            )
            footer_html = (
                '\n<footer style="margin-top:3rem;padding-top:1rem;'
                'border-top:1px solid #0f3460;color:#8888aa;font-size:0.85rem;'
                'text-align:center;">LATERALUS Documentation</footer>'
            )

            # Try to inject nav and footer into the rendered HTML
            if '<body' in full_html:
                # Insert nav after the opening body tag (and any attributes)
                import re
                full_html = re.sub(r'(<body[^>]*>)', r'\1' + nav_html, full_html, count=1)
            else:
                full_html = nav_html + full_html

            if '</body>' in full_html:
                full_html = full_html.replace('</body>', footer_html + '\n</body>', 1)
            else:
                full_html = full_html + footer_html

            html_file.write_text(full_html, encoding="utf-8")
            success += 1
        except Exception as e:
            print(f"Error building {rel}: {e}")
            failed += 1

    print(f"Built {success} files, {failed} failed")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build Lateralus Documentation")
    parser.add_argument("--output", type=Path, help="Output directory")
    args = parser.parse_args()
    build_docs(args.output)