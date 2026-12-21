"""Check the exact Furatena artifact staged for GitHub Pages."""

import json
import os
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import pytest

ORIGIN = "https://lbliii.github.io"
MOUNT = "/patitas/"
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def public() -> Path:
    output = os.environ.get("PATITAS_PAGES_OUTPUT")
    if not output:
        pytest.skip("set PATITAS_PAGES_OUTPUT to the staged guide (docs/architecture-guide.md)")
    return Path(output)


def _missing_html(public: Path) -> list[Path]:
    # A publisher can emit Markdown and a JSON search index even when HTML rendering fails.
    expected = {public / "index.html", public / "docs/index.html", public / "api/index.html"}
    expected.update(page.with_suffix(".html") for page in public.rglob("index.md"))
    return sorted(
        page.relative_to(public)
        for page in expected
        if not page.is_file() or not page.stat().st_size
    )


def test_rejects_json_homepage_and_incomplete_guide(tmp_path: Path):
    (tmp_path / "index.json").write_text("{}")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/index.md").write_text("# Guide")
    (tmp_path / "api").mkdir()
    (tmp_path / "api/index.html").touch()
    assert _missing_html(tmp_path) == [
        Path("api/index.html"),
        Path("docs/index.html"),
        Path("index.html"),
    ]


def test_production_build_emits_html_for_guides_and_dated_releases(public: Path):
    assert not _missing_html(public)
    home = (public / "index.html").read_text(encoding="utf-8")
    assert "<h1>Markdown,<br><em>unfolded.</em></h1>" in home
    assert 'href="#heading"' in home and 'id="heading"' in home
    assert home.count('name="paper"') == 3
    assert '&lt;h2 id="install"&gt;Install&lt;/h2&gt;' in home
    for filename in ("sculpture.jpg", "sculpture-m.jpg"):
        asset = "docs-presentation/folio/branding/" + filename
        assert MOUNT + asset in home and (public / asset).stat().st_size > 0
    guide = (public / "docs/get-started/index.html").read_text(encoding="utf-8")
    assert re.search(r"<h1\b[^>]*>Render Markdown as HTML in Python with Patitas</h1>", guide)
    release = (public / "releases/0.5.0/index.html").read_text(encoding="utf-8")
    blocks = re.findall(r'<script[^>]* type="application/ld\+json">(.*?)</script>', release, re.S)
    articles = [json.loads(block) for block in blocks]
    article = next(item for item in articles if item["@type"] == "TechArticle")
    assert article["datePublished"].startswith("2026-12-13")


def test_generated_node_examples_are_literal(public: Path):
    nodes = public / "api/patitas/nodes"
    markdown = (nodes / "index.md").read_text()
    assert "```markdown\n:::{name} title\n:option: value\ncontent\n:::\n```" in markdown
    assert '<a href="url" title="title">text</a>' in markdown
    html = (nodes / "index.html").read_text()
    assert '`<sup><a href="#fn-1">1</a></sup>`' in markdown
    assert "<code>&lt;sup&gt;" in html
    assert "&amp;lt;sup" not in html
    assert "&amp;lt;img" not in html
    assert "<code>**text**</code>" in html


class _Page(HTMLParser):
    def __init__(self, source: str):
        super().__init__()
        self.ids = set()
        self.links = set()
        self.hosts_sidebar = False
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"])
        if tag == "a" and values.get("name"):
            self.ids.add(values["name"])
        if values.get("data-fura-nav-src"):
            self.hosts_sidebar = True
            self.links.add(values["data-fura-nav-src"])
        for key in ("href", "src", "poster", "action", "data-url"):
            if values.get(key):
                self.links.add(values[key])
        if tag == "meta" and (values.get("property") or values.get("name")) in {
            "og:image",
            "twitter:image",
            "og:url",
            "bengal:index_url",
        }:
            self.links.add(values["content"])


def _broken_links(public: Path, pages: dict[str, _Page]) -> set[str]:
    files = {p.relative_to(public).as_posix() for p in public.rglob("*") if p.is_file()}
    broken = set()
    # The mobile sidebar is inserted into a guide. Its return link must
    # work in every guide that can host the shared navigation.
    hosts = [page.ids for page in pages.values() if page.hosts_sidebar]
    shared_ids = set.intersection(*hosts) if hosts else set()
    for path, page in pages.items():
        base = ORIGIN + MOUNT + path.removesuffix("index.html")
        for link in page.links:
            if path.startswith("_nav/") and path.endswith("/sidebar.html") and link.startswith("#"):
                if unquote(link[1:]) not in shared_ids:
                    broken.add(f"{path}: missing guide anchor {link}")
                continue
            url = urlsplit(urljoin(base, link))
            target = unquote(url.path)
            if url.hostname == "github.com" and target.startswith("/lbliii/patitas/blob/main/"):
                source = target.removeprefix("/lbliii/patitas/blob/main/")
                if not (REPO / source).is_file():
                    broken.add(f"{path}: missing repository file {source}")
                continue
            if url.hostname != "lbliii.github.io":
                continue
            if target == MOUNT.rstrip("/"):
                target = MOUNT
            if not target.startswith(MOUNT):
                # Other projects on the same Pages host are external destinations.
                if not urlsplit(link).netloc:
                    broken.add(f"{path}: outside site {link}")
                continue
            target = target.removeprefix(MOUNT)
            if not target or target.endswith("/"):
                target += "index.html"
            elif target not in files and target + "/index.html" in files:
                target += "/index.html"
            if target not in files:
                broken.add(f"{path}: missing file {link}")
            elif (
                url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids
            ):
                broken.add(f"{path}: missing anchor {link}")
    return broken


def test_sidebar_links_resolve_in_host_guides_and_require_real_files(tmp_path: Path):
    sidebar = "_nav/en/sidebar.html"
    (tmp_path / sidebar).parent.mkdir(parents=True)
    (tmp_path / sidebar).touch()
    host = f'<aside data-fura-nav-src="/patitas/{sidebar}"></aside>'
    pages = {
        "index.html": _Page(host + '<main id="page-content"></main>'),
        sidebar: _Page('<a href="#page-content">Return</a><a href="/patitas/missing/">Missing</a>'),
    }
    missing = f"{sidebar}: missing file /patitas/missing/"
    assert _broken_links(tmp_path, pages) == {missing}
    pages["other.html"] = _Page(host)
    assert _broken_links(tmp_path, pages) == {
        missing,
        f"{sidebar}: missing guide anchor #page-content",
    }
    (tmp_path / sidebar).unlink()
    assert f"index.html: missing file /patitas/{sidebar}" in _broken_links(tmp_path, pages)


def test_link_audit_resolves_relative_paths_and_checks_decoded_fragments(tmp_path: Path):
    (tmp_path / "index.html").touch()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/index.html").touch()
    pages = {
        "index.html": _Page('<a href="docs/?tab=1#caf%C3%A9">Guide</a>'),
        "docs/index.html": _Page(
            '<h1 id="café">Guide</h1><a href="../#missing">Home</a>'
            '<img src="/patitas/missing.png"><link href="/rss.xml">'
            '<a href="https://lbliii.github.io/kida/">Kida</a>'
        ),
    }
    assert _broken_links(tmp_path, pages) == {
        "docs/index.html: missing anchor ../#missing",
        "docs/index.html: missing file /patitas/missing.png",
        "docs/index.html: outside site /rss.xml",
    }


def test_published_links_and_version_tags(public: Path):
    pages = {
        path.relative_to(public).as_posix(): _Page(path.read_text(encoding="utf-8"))
        for path in public.rglob("*.html")
    }
    home = pages["index.html"]
    assert MOUNT + "rss.xml" in home.links
    manifest_url = next(
        url for url in home.links if urlsplit(url).path.endswith("/site.webmanifest")
    )
    assert urlsplit(manifest_url).path == MOUNT + "docs-theme/branding/site.webmanifest"
    manifest = json.loads((public / "docs-theme/branding/site.webmanifest").read_text())
    for icon in manifest["icons"]:
        home.links.add(urljoin(manifest_url, icon["src"]))
    legacy = json.loads((public / "site.webmanifest").read_text())
    assert legacy["start_url"] == MOUNT
    home.links.update(icon["src"] for icon in legacy["icons"])
    for filename, selector in (
        ("rss.xml", ".//link"),
        ("sitemap.xml", ".//{*}loc"),
        ("sitemaps/patitas.xml", ".//{*}loc"),
    ):
        for node in ET.parse(public / filename).findall(selector):
            home.links.add(node.text)
    search = json.loads((public / "search.json").read_text(encoding="utf-8"))
    home.links.update(item["url"] for item in search["entries"])
    broken = _broken_links(public, pages)
    assert not broken, "\n".join(sorted(broken))
    # A missing link cannot fail a crawl. Require each release to lead to its
    # exact dotted taxonomy page, and the tag page back to that release.
    feed = ET.parse(public / "rss.xml")
    feed_links = {node.text for node in feed.findall(".//item/link")}
    assert feed_links
    for source in (REPO / "site/content/releases").glob("[0-9]*.md"):
        version = source.stem
        tag = f"tags/{version}/"
        release = f"releases/{version}/"
        assert ORIGIN + MOUNT + release in feed_links
        # Standalone tag pages do not contain the fragment selected by Furatena's
        # boosted navigation. They need a full browser navigation from the guide.
        release_html = (public / release / "index.html").read_text()
        assert f'<a href="{MOUNT}{tag}" hx-boost="false">' in release_html
        assert MOUNT + tag in pages[release + "index.html"].links
        assert MOUNT + release in pages[tag + "index.html"].links
        assert MOUNT + tag in pages["tags/index.html"].links
