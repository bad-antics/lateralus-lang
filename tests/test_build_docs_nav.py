"""
tests/test_build_docs_nav.py — navigation links must resolve for nested pages.

Regression for issue #3173: build_docs() injected the same root-relative nav
links into every page, so docs under blog/ pointed at non-existent
blog/index.html etc. The nav must be relative to each page's depth.
"""
import importlib.util
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


def _load_builder():
    path = ROOT / "scripts" / "build_docs.py"
    spec = importlib.util.spec_from_file_location("build_docs_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _nav_links(page: pathlib.Path):
    html = page.read_text(encoding="utf-8")
    assert "<nav " in html, f"no nav injected into {page}"
    nav = html.split("<nav ", 1)[1].split("</nav>", 1)[0]
    return re.findall(r'href="([^"]+)"', nav)


def _run_build(tmp_path, pages):
    docs = tmp_path / "docs"
    out = tmp_path / "site"
    for rel, title in pages.items():
        target = docs / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"# {title}\n\nBody text.\n", encoding="utf-8")

    builder = _load_builder()
    builder.PROJECT_ROOT = tmp_path
    builder.build_docs(out)
    return out


def test_nested_nav_links_resolve(tmp_path):
    pages = {
        "index.ltlml": "Home",
        "tutorial.ltlml": "Tutorial",
        "language-spec.ltlml": "Spec",
        "architecture.ltlml": "Architecture",
        "quick-reference.ltlml": "Reference",
        "blog/post.ltlml": "Post",
        "blog/deep/post.ltlml": "Deep post",
    }
    out = _run_build(tmp_path, pages)

    for rel in pages:
        page = out / rel.replace(".ltlml", ".html")
        assert page.is_file(), f"missing generated page {page}"
        links = _nav_links(page)
        assert len(links) == 5
        for href in links:
            assert (page.parent / href).resolve().is_file(), (
                f"{page.relative_to(out)}: nav link {href!r} does not resolve"
            )


def test_root_nav_links_unchanged(tmp_path):
    pages = {
        "index.ltlml": "Home",
        "tutorial.ltlml": "Tutorial",
        "language-spec.ltlml": "Spec",
        "architecture.ltlml": "Architecture",
        "quick-reference.ltlml": "Reference",
        "blog/post.ltlml": "Post",
    }
    out = _run_build(tmp_path, pages)
    assert _nav_links(out / "index.html") == [
        "index.html",
        "tutorial.html",
        "language-spec.html",
        "architecture.html",
        "quick-reference.html",
    ]
    assert _nav_links(out / "blog" / "post.html") == [
        "../index.html",
        "../tutorial.html",
        "../language-spec.html",
        "../architecture.html",
        "../quick-reference.html",
    ]
