"""Exercise the deployed site with the optional docs group installed."""

import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import pytest

ORIGIN = "https://lbliii.github.io"
MOUNT = "/patitas/"
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def public(tmp_path_factory) -> Path:
    # CI must validate the exact directory about to be uploaded.
    if "PATITAS_PAGES_OUTPUT" in os.environ:
        return Path(os.environ["PATITAS_PAGES_OUTPUT"])
    if find_spec("bengal") is None:
        pytest.skip("local production builds require the docs dependency group")
    tmp_path = tmp_path_factory.mktemp("pages")
    site = tmp_path / "site"
    for folder in ("content", "config", "templates"):
        shutil.copytree(REPO / "site" / folder, site / folder)
    shutil.copyfile(REPO / "site" / "build.py", site / "build.py")
    shutil.copytree(REPO / "src" / "patitas", tmp_path / "src" / "patitas")
    subprocess.run(
        [sys.executable, "build.py"],
        cwd=site,
        check=True,
        timeout=120,
    )

    return site / "public"


def _missing_html(public: Path) -> list[Path]:
    # Bengal can emit Markdown and a JSON search index even when HTML rendering fails.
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
    assert "Why Use Patitas" in (public / "index.html").read_text(encoding="utf-8")
    assert "Get Started" in (public / "docs/get-started/index.html").read_text(encoding="utf-8")
    release = (public / "releases/0.5.0/index.html").read_text(encoding="utf-8")
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', release, re.S)
    articles = [json.loads(block) for block in blocks]
    article = next(item for item in articles if item["@type"] == "TechArticle")
    assert article["datePublished"].startswith("2026-12-13")


class _Page(HTMLParser):
    def __init__(self, source: str):
        super().__init__()
        self.ids = set()
        self.links = set()
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"])
        if tag == "a" and values.get("name"):
            self.ids.add(values["name"])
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
    for path, page in pages.items():
        base = ORIGIN + MOUNT + path.removesuffix("index.html")
        for link in page.links:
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
    assert MOUNT + "site.webmanifest" in home.links
    manifest = json.loads((public / "site.webmanifest").read_text(encoding="utf-8"))
    for icon in manifest["icons"]:
        home.links.add(icon["src"])
    for filename, selector in (("rss.xml", ".//link"), ("sitemap.xml", ".//{*}loc")):
        for node in ET.parse(public / filename).findall(selector):
            home.links.add(node.text)
    search = json.loads((public / "index.json").read_text(encoding="utf-8"))
    home.links.update(item["url"] for item in search["pages"])
    broken = _broken_links(public, pages)
    assert not broken, "\n".join(sorted(broken))
    # A missing link cannot fail a crawl. Require each release to lead to its
    # exact dotted taxonomy page, and the tag page back to that release.
    for source in (REPO / "site/content/releases").glob("[0-9]*.md"):
        version = source.stem
        tag = f"tags/{version}/"
        release = f"releases/{version}/"
        assert MOUNT + tag in pages[release + "index.html"].links
        assert MOUNT + release in pages[tag + "index.html"].links
        assert MOUNT + tag in pages["tags/index.html"].links
