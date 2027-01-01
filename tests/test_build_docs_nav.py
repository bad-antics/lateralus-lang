"""Regression test for the navigation bar inserted by scripts/build_docs.py."""

from html.parser import HTMLParser
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[1]
PAGES = ("index", "tutorial", "language-spec", "architecture", "quick-reference")


class NavLinks(HTMLParser):
    """Collect the links inside the generated navigation bar."""

    def __init__(self) -> None:
        super().__init__()
        self.in_nav = False
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Record each navigation target in document order."""
        if tag == "nav":
            self.in_nav = True
        elif tag == "a" and self.in_nav:
            self.links.append(dict(attrs).get("href") or "")

    def handle_endtag(self, tag: str) -> None:
        """Stop collecting links at the end of the bar."""
        if tag == "nav":
            self.in_nav = False


class BuildDocsNavTest(unittest.TestCase):
    """Exercise the standalone documentation builder at multiple depths."""

    def test_nav_targets_at_each_depth(self) -> None:
        """All five links must resolve to the root pages at every depth."""
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for path in ("scripts/build_docs.py", "lateralus_lang/markup.py"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                copyfile(ROOT / path, root / path)
            pages = (*PAGES, "blog/release", "blog/archive/release")
            for page in pages:
                source = root / "docs" / (page + ".ltlml")
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text("# Test page\n", encoding="utf-8")
            output = root / "custom output"
            subprocess.run(
                [sys.executable, "-ISB", "scripts/build_docs.py", "-o", str(output)],
                cwd=root, check=True, capture_output=True, text=True,
            )
            expected = [(output / (name + ".html")).as_uri() for name in PAGES]
            for page in pages:
                with self.subTest(page=page):
                    generated = output / (page + ".html")
                    nav = NavLinks()
                    nav.feed(generated.read_text(encoding="utf-8"))
                    actual = [urljoin(generated.as_uri(), href) for href in nav.links]
                    self.assertEqual(expected, actual)


if __name__ == "__main__":
    unittest.main()
