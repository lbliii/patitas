"""Verify Furatena's Pages artifact and keep old bookmarks usable."""

import json
import os
import shutil
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import format_datetime
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

import yaml

site = Path(__file__).resolve().parent
output = Path(os.environ.get("FURA_OUTPUT_ROOT", site)).resolve()
public = output / "pages"
prefix = "/patitas/"
origin = "https://lbliii.github.io" + prefix


def stage() -> None:
    """Package only browser assets and portable metadata for GitHub Pages."""
    # Keep the original export (including its build manifest) intact for inspection.
    shutil.copytree(
        output / "public",
        public,
        ignore=shutil.ignore_patterns(
            "__pycache__", "*.py", "*.pyc", "AGENTS.md", "export.manifest.json"
        ),
    )
    # Furatena 0.3 freezes only the standard icon and manifest filenames.
    artwork = Path("branding/landscape.svg")
    shutil.copyfile(site / "theme/assets" / artwork, public / "docs-theme" / artwork)
    # Only remove Furatena's dynamic preview URLs from the static copy.
    image_meta = f'<meta id="fura-doc-og-image" property="og:image" content="{origin}og/'
    feed = f'<link rel="alternate" type="application/rss+xml" href="{prefix}rss.xml">'
    for page in public.rglob("*.html"):
        head, end, body = page.read_text().partition("</head>")
        if not end:
            continue
        if not (public / "og").is_dir():
            head = "".join(
                line
                for line in head.splitlines(keepends=True)
                if not line.lstrip().startswith(image_meta)
            )
        page.write_text(head + feed + end + body)
    # Keep previously installed web apps on the old manifest URL.
    branding = "docs-theme/branding/"
    manifest = json.loads((public / branding / "site.webmanifest").read_text())
    manifest["start_url"] = prefix
    for icon in manifest["icons"]:
        icon["src"] = prefix + branding + icon["src"]
    (public / "site.webmanifest").write_text(json.dumps(manifest, indent=2) + "\n")
    publish_releases()
    root = site.parent.as_posix() + "/"
    for metadata in public.rglob("*.json"):
        text = metadata.read_text()
        if root in text:
            portable = text.replace(root, "")
            json.loads(portable)
            metadata.write_text(portable)


def publish_releases() -> None:
    """Retain subscribers, release dates and stable item IDs during the migration."""
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "Patitas"
    ET.SubElement(channel, "link").text = origin
    ET.SubElement(channel, "description").text = "Patitas release notes"
    releases = []
    for source in (site / "content/releases").glob("[0-9]*.md"):
        meta = yaml.safe_load(source.read_text().split("---", 2)[1])
        if meta.get("draft"):
            continue
        releases.append((meta["date"], source.stem, meta))

    for day, version, meta in sorted(releases, reverse=True):
        route = f"releases/{version}/"
        page = public / route / "index.html"
        html = page.read_text()
        marker = 'id="fura-doc-jsonld" type="application/ld+json">{'
        if html.count(marker) != 1:
            raise ValueError(f"Review Furatena release metadata for {route}")
        html = html.replace(marker, marker + f'"datePublished": "{day.isoformat()}",')
        # Keep the dotted version links that readers bookmarked before Furatena.
        tag = f"tags/{version}/"
        link = f'<a href="{prefix}{tag}" hx-boost="false">Version {escape(version)}</a>'
        if "</h1>" not in html:
            raise ValueError(f"Missing release heading for {route}")
        page.write_text(html.replace("</h1>", f"</h1><p>{link}</p>", 1))
        write_tag_page(
            tag, f"Version {version}", [(route, meta["description"]), ("tags/", "All release tags")]
        )

        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = str(meta["title"])
        ET.SubElement(item, "link").text = origin + route
        ET.SubElement(item, "guid", isPermaLink="false").text = prefix + route
        ET.SubElement(item, "description").text = meta["description"]
        midnight = datetime.combine(day, datetime.min.time(), tzinfo=UTC)
        ET.SubElement(item, "pubDate").text = format_datetime(midnight)
    write_tag_page(
        "tags/",
        "Release tags",
        [(f"tags/{version}/", version) for _, version, _ in sorted(releases, reverse=True)],
    )
    ET.ElementTree(rss).write(public / "rss.xml", encoding="utf-8", xml_declaration=True)


def write_tag_page(route: str, title: str, links: list[tuple[str, str]]) -> None:
    page = public / route / "index.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    items = "".join(
        f'<li><a href="{escape(prefix + path)}">{escape(label)}</a></li>' for path, label in links
    )
    with page.open("x") as output:
        output.write(
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{escape(title)} · Patitas</title>"
            "<style>body{font:1.1rem/1.7 system-ui;max-width:42rem;margin:3rem auto;"
            "padding:0 1rem;color-scheme:light dark}</style>"
            f'<main><a href="{prefix}">Patitas</a><h1>{escape(title)}</h1>'
            f'<ul>{items}</ul><a href="{prefix}search/">Search all topics</a></main></html>'
        )


def verify_product_pages() -> None:
    """Check the frozen view, cross-links and searchable Markdown for product pages."""
    home = (public / "index.html").read_text()
    if 'class="panorama"' not in home or 'name="comparison"' not in home:
        raise ValueError("The home view did not render the product example")
    if not (public / "docs-theme/branding/landscape.svg").stat().st_size:
        raise ValueError("Missing homepage artwork")
    entries = json.loads((public / "search.json").read_text())["entries"]
    indexed = {urlsplit(entry["url"]).path for entry in entries}
    for section in ("product", "use-cases"):
        overview = (public / section / "index.html").read_text()
        for source in (site / "content" / section).glob("*.md"):
            slug = section if source.stem == "_index" else f"{section}/{source.stem}"
            path = f"{prefix}{slug}/"
            html = (public / slug / "index.html").read_text()
            if 'class="intro"' not in html or not (public / slug / "index.md").stat().st_size:
                raise ValueError(f"Incomplete product view for {path}")
            if path not in indexed or f'href="{path}"' not in home:
                raise ValueError(f"Missing search entry or home link for {path}")
            if slug != section and f'href="{path}"' not in overview:
                raise ValueError(f"Missing overview link for {path}")


def verify() -> None:
    verify_product_pages()
    catalog = json.loads((public / "catalog.json").read_text())
    if not catalog["pages"] or not (public / "search.json").stat().st_size:
        raise ValueError("Empty documentation export")
    for page in catalog["pages"]:
        url = page["url"]
        if not url.startswith(prefix):
            raise ValueError(f"Unexpected project URL {url}")
        folder = public / url.removeprefix(prefix)
        if not (folder / "index.html").is_file():
            raise ValueError(f"Missing HTML for {url}")
    for route in ("", "docs/", "docs/get-started/"):
        index = public / route / "index.html"
        canonical = f'rel="canonical" href="{origin}{route}"'
        if canonical not in index.read_text() or not (index.parent / "index.md").is_file():
            raise ValueError(f"Check canonical URL and Markdown for {index}")
    for name in ("llms.txt", "sitemap.xml"):
        if not (public / name).stat().st_size:
            raise ValueError(f"Empty {name}")


def forward(source: str, target: str) -> None:
    # Never overwrite a canonical document or silently redirect to a missing page.
    output = public / source / "index.html"
    destination = public / urlsplit(target).path / "index.html"
    if not output.resolve().is_relative_to(public) or not destination.resolve().is_relative_to(
        public
    ):
        raise ValueError("Expected paths inside the export")
    if not destination.is_file() or output.exists():
        raise ValueError(f"Invalid forwarding rule {source} -> {target}")
    output.parent.mkdir(parents=True, exist_ok=True)
    url = escape(prefix + target)
    output.write_text(
        '<!doctype html><meta charset="utf-8"><title>Documentation moved</title>'
        '<meta name="robots" content="noindex">'
        f'<link rel="canonical" href="{escape(origin + target)}">'
        f'<meta http-equiv="refresh" content="0;url={url}">'
        f'<a href="{url}">Continue to the documentation</a>\n'
    )


if __name__ == "__main__":
    stage()
    verify()
    for rule in (site / "legacy-urls.tsv").read_text().splitlines():
        forward(*rule.split("\t"))
