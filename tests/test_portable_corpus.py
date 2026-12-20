"""End-to-end checks for moving Patitas sources to an independent CommonMark reader."""

import json
import os
import posixpath
import shutil
import subprocess
import sys
from itertools import pairwise
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest
from markdown_it import MarkdownIt
from markdown_it.token import Token

from patitas.frontmatter import parse_frontmatter

CORPUS = Path(__file__).parent / "fixtures/portable"


def export(*args: str | Path) -> subprocess.CompletedProcess[bytes]:
    # The child must use this checkout even when pytest adds src to its own sys.path.
    return subprocess.run(
        [sys.executable, "-m", "patitas.export", *args],
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
        capture_output=True,
        timeout=30,
    )


def read(path: Path) -> list[Token]:
    return MarkdownIt("commonmark").parse(path.read_text(encoding="utf-8"))


def fences(tokens: list[Token]) -> list[tuple[str, bytes]]:
    return [(t.info, t.content.encode()) for t in tokens if t.type == "fence"]


def links(tokens: list[Token]) -> list[str]:
    return [
        str(child.attrs["href"])
        for token in tokens
        for child in token.children or []
        if child.type == "link_open"
    ]


def tree(root: Path) -> dict[Path, bytes]:
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_nested_tabs_survive_as_ordered_commonmark(tmp_path: Path) -> None:
    source = CORPUS / "source"
    dest = tmp_path / "manual"
    result = export(source, "--base-path", "/manual", "--strict", "-o", dest)
    assert result.returncode == 0, result.stderr
    assert result.stdout == result.stderr == b""
    assert tree(dest) == tree(CORPUS / "expected")

    page = read(dest / "guide/start.md")
    examples = fences(page)
    assert [language for language, _ in examples] == ["python", "sh"]
    assert examples == fences(read(source / "guide/start.md"))
    # The quote belongs after Python and before its command, never under Shell or Hosted.
    assert [
        (t.level, t.info if t.type == "fence" else t.content)
        for t in page
        if t.type == "fence" or (t.type == "inline" and (t.level > 1 or t.content.startswith("**")))
    ] == [
        (1, "**Local**"),
        (1, "**Python**"),
        (2, "**Warning — Before running**"),
        (2, "Back up your changes."),
        (0, "python"),
        (1, "**Shell**"),
        (0, "sh"),
        (1, "**Hosted**"),
    ]
    assert links(read(dest / "_index.md")) == ["guide/start.md#setup"]
    assert links(page) == ["../_index.md#home", "#setup"]
    spans = [c.content for t in page for c in t.children or [] if c.type == "code_inline"]
    assert spans == ['print("`")']


@pytest.mark.parametrize(
    ("name", "diagnostic"),
    [
        ("unknown", b"unknown.md:1: unresolved role 'unlisted'"),
        ("include", b"include.md:3: include: needs a snapshot"),
    ],
)
def test_literal_fallback_and_strict_stdout(name: str, diagnostic: bytes) -> None:
    source = CORPUS / f"{name}.md"
    permissive = export(source)
    assert permissive.returncode == 0
    assert diagnostic in permissive.stderr
    assert permissive.stdout == (CORPUS / f"{name}.expected.md").read_bytes()

    strict = export(source, "--strict")
    assert strict.returncode == 1
    assert diagnostic in strict.stderr
    assert strict.stdout == b""


def test_snapshot_requires_both_path_and_block_before_writing_tree(tmp_path: Path) -> None:
    source = shutil.copytree(CORPUS / "source", tmp_path / "source")
    # A valid index precedes the unresolved page in traversal order.
    shutil.copyfile(CORPUS / "include.md", source / "include.md")
    dest = tmp_path / "output"
    args = (source, "--base-path", "/manual", "--strict", "-o", dest, "--resolutions")
    before = tree(tmp_path)
    stale = export(*args, CORPUS / "stale.json")
    assert stale.returncode == 1
    assert b"include.md:3: include: needs a snapshot" in stale.stderr
    assert stale.stdout == b""
    assert not dest.exists()
    assert tree(tmp_path) == before

    snapshot = tmp_path / "fresh.json"
    block = ":::{include} new.md\n:::"
    snapshot.write_text(json.dumps({"include.md": {block: "Current text."}}), encoding="utf-8")
    fresh = export(*args, snapshot)
    assert fresh.returncode == 0, fresh.stderr
    assert fresh.stdout == fresh.stderr == b""
    assert tree(dest) == {
        **tree(CORPUS / "expected"),
        Path("include.md"): b"# Appendix\n\nCurrent text.\n",
    }


@pytest.mark.parametrize("directory", [False, True], ids=["file", "tree"])
def test_existing_destination_is_untouched(tmp_path: Path, directory: bool) -> None:
    source = CORPUS / "source"
    dest = tmp_path / "existing"
    if directory:
        dest.mkdir()
        (dest / "_index.md").write_bytes(b"keep this page")
    else:
        source = source / "guide/start.md"
        dest.write_bytes(b"keep this file")
    before = tree(tmp_path)
    result = export(source, "-o", dest)
    assert result.returncode == 2
    assert b"output already exists" in result.stderr
    assert result.stdout == b""
    assert tree(tmp_path) == before


def test_structured_frontmatter_survives_in_commonmark(tmp_path: Path) -> None:
    src, dest = tmp_path / "source", tmp_path / "portable"
    (src / "docs").mkdir(parents=True)
    (src / "docs/_index.md").write_text("# Start\n")
    (src / "_index.md").write_text("""---
title: Release
description: Already covered in the body
tags: [internal]
cascade: {template: hidden}
added:
  - 'New `render()`'
  - 'Read [the guide](/manual/docs/)'
changed: [Faster builds]
fixed: [Missing links]
cta_buttons:
  - {text: 'Start [here]', url: '/manual/docs/?x=1#intro', style: primary}
---

# Release

Existing prose.
""")
    (src / "team.md").write_text("""---
title: Team
bio: Building the ecosystem.
social: {github: owner/project, website: 'https://example.org/'}
resume:
  name: Example Team
  metrics: [{value: 0, label: Build steps, icon: zap}]
  experience:
    - role: Developer
      highlights: [First, Second]
    - role: Maintainer
      tech: [Python, Kida]
  projects:
    - name: Exporter
      url: /docs/
---
""")
    (src / "home.md").write_text("---\ntitle: Home\ndescription: The only copy.\n---\n")
    result = export(src, "--base-path", "/manual", "--strict", "-o", dest)
    assert result.returncode == 0, result.stderr
    release = read(dest / "_index.md")
    assert [release[i + 1].content for i, t in enumerate(release) if t.type == "heading_open"] == [
        "Release",
        "Added",
        "Changed",
        "Fixed",
    ]
    assert [c.content for t in release for c in t.children or [] if c.type == "code_inline"] == [
        "render()"
    ]
    assert links(release) == ["docs/_index.md", "docs/_index.md?x=1#intro"]
    md = (dest / "_index.md").read_text()
    assert md.startswith("# Release\n") and md.endswith("Existing prose.\n")
    assert "Faster builds" in md and "Missing links" in md
    assert all(word not in md for word in ("Already covered", "internal", "hidden", "primary"))
    profile = read(dest / "team.md")
    assert links(profile) == ["https://example.org/", "docs/_index.md"]
    text = "\n".join(t.content for t in profile if t.type == "inline")
    expected = [
        "Building the ecosystem.",
        "owner/project",
        "Example Team",
        "0",
        "Build steps",
        "Developer",
        "First",
        "Second",
        "Maintainer",
        "Python",
        "Kida",
        "Exporter",
    ]
    positions = [text.index(item) for item in expected]
    assert positions == sorted(positions)
    assert "zap" not in text
    assert (dest / "home.md").read_text().strip() == "# Home\n\nThe only copy."


def test_published_routes_are_relative_to_the_exported_file(tmp_path: Path) -> None:
    src, dest = tmp_path / "source", tmp_path / "portable"
    for path in [
        "docs/concepts/http3.md",
        "docs/reference/events/_index.md",
        "docs/tutorials/layout.md",
        "docs/layout.md",
        "docs/tutorials/guide.md",
        "docs/quality/production.md",
    ]:
        page = src / path
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text("# Target\n")
    guide = Path("docs/tutorials/guide.md")
    (src / guide).write_text("""[Table](../../concepts/http3/?a=1&b=2#dynamic-table)
[Local](../layout/)
[Events][events]

[events]: ../../reference/events/
""")
    (src / "releases").mkdir()
    (src / "releases/0.14.0.md").write_text("[Deploy](../../docs/quality/production/)\n")
    result = export(src, "--strict", "-o", dest)
    assert result.returncode == 0, result.stderr
    assert links(read(dest / guide)) == [
        "../concepts/http3.md?a=1&b=2#dynamic-table",
        "../layout.md",
        "../reference/events/_index.md",
    ]
    assert links(read(dest / "releases/0.14.0.md")) == ["../docs/quality/production.md"]


def test_unrepresentable_frontmatter_blocks_strict_export(tmp_path: Path) -> None:
    source, dest = tmp_path / "bad.md", tmp_path / "export.md"
    source.write_text("""---
title: Review
cta_buttons: [{text: Missing}]
resume: &loop {experience: [*loop]}
custom: {private: withheld}
---
{unknown}`body`
""")
    result = export(source, "--strict", "-o", dest)
    assert result.returncode == 1 and not dest.exists()
    assert all(key in result.stderr for key in (b"cta_buttons", b"resume", b"custom", b"bad.md:7:"))
    result = export(source)
    assert result.returncode == 0
    assert b"withheld" not in result.stdout + result.stderr
    assert b"body" in result.stdout


@pytest.mark.parametrize("strict", [True, False])
@pytest.mark.parametrize(
    "payload",
    [
        r'{"guide.md": {}, "guide\u002emd": {}}',
        r'{"guide.md": {":::{related}\n:::": "One", ":::{related}\n:::": "Two"}}',
    ],
)
def test_duplicate_snapshot_keys_are_fatal_before_output(tmp_path, payload, strict):
    src = tmp_path / "input"
    src.mkdir()
    (src / "guide.md").write_text(":::{related}\n:::\n")
    snapshot = tmp_path / "resolutions.json"
    snapshot.write_text(payload)
    dest = tmp_path / "out"
    result = export(src, "--resolutions", snapshot, "-o", dest, *(["--strict"] if strict else []))
    assert result.returncode == 2
    assert b"duplicate key in resolutions" in result.stderr
    assert not result.stdout and not dest.exists()


def test_repeated_source_uses_one_snapshot_without_recursive_expansion(tmp_path):
    source = tmp_path / "guide.md"
    block = ":::{include} local.md\n:::"
    source.write_text(f"{block}\n\n{block}\n")
    snapshot = tmp_path / "resolutions.json"
    snapshot.write_text(json.dumps({"guide.md": {block: "Read `[[unexpanded]]`."}}))
    result = export(source, "--strict", "--resolutions", snapshot)
    assert result.returncode == 0, result.stderr
    assert result.stdout == b"Read `[[unexpanded]]`.\n\nRead `[[unexpanded]]`.\n"


@pytest.mark.parametrize("strict", [True, False])
def test_malformed_last_page_never_writes_a_partial_tree(tmp_path, strict):
    src = tmp_path / "input"
    src.mkdir()
    (src / "a.md").write_text("Safe\n")
    (src / "z.md").write_text("# Last\n\n:::{note}\nOops\n")
    dest = tmp_path / "out"
    result = export(src, "-o", dest, *(["--strict"] if strict else []))
    assert result.returncode == 2
    assert b"z.md: line 3: unclosed note directive" in result.stderr
    assert not result.stdout and not dest.exists()


def test_real_patitas_site_is_reproducible_with_local_links_and_intact_examples(tmp_path):
    source = Path(__file__).parents[1] / "site/content"
    snapshots = CORPUS / "site-resolutions.json"
    dest = tmp_path / "strict"
    repeat = tmp_path / "plain"
    args = (source, "--base-path", "/patitas", "--resolutions", snapshots)
    for folder, flags in [(dest, ["--strict"]), (repeat, [])]:
        result = export(*args, *flags, "-o", folder)
        assert result.returncode == 0, result.stderr
        assert not result.stdout and not result.stderr
    assert tree(dest) == tree(repeat)
    pages = {
        path.relative_to(source)
        for path in source.rglob("*.md")
        if path.is_file() and not path.is_symlink()
    }
    assert set(tree(dest)) == pages

    # The approved fixture is deliberately offline. Reject obsolete keys as well
    # as missing ones, and verify its rendered links along with authored links.
    for name, mapping in json.loads(snapshots.read_text()).items():
        for block, output in mapping.items():
            assert block in (source / name).read_text()
            assert output in (dest / name).read_text()

    reader = MarkdownIt("commonmark")
    parsed = {name: read(dest / name) for name in pages}
    for name, tokens in parsed.items():
        _, body = parse_frontmatter((source / name).read_text())
        assert fences(tokens) == fences(reader.parse(body)), name
        for href in links(tokens):
            url = urlsplit(href)
            if url.scheme or url.netloc:
                continue
            target = name
            if url.path:
                target = Path(posixpath.normpath((name.parent / unquote(url.path)).as_posix()))
            assert target in pages, (name, href)
            if url.fragment:
                # Step headings and API names lose punctuation in fragment IDs.
                punctuation = str.maketrans("", "", ":()")
                headings = {
                    token.content.casefold().translate(punctuation).replace(" ", "-")
                    for prev, token in pairwise(parsed[target])
                    if prev.type == "heading_open" and token.type == "inline"
                }
                assert unquote(url.fragment) in headings, (name, href)
