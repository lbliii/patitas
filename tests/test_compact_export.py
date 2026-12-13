"""Export only local attributes and peer labels. Preserve literal and nested content."""

import json
import sys
from pathlib import Path

import pytest
from markdown_it import MarkdownIt

from patitas import Markdown
from patitas._commonmark import _Export
from patitas.export import _main


def fixture(name):
    return json.loads((Path(__file__).parent / f"fixtures/compact/{name}.json").read_text())


@pytest.mark.parametrize(
    "name",
    [
        "kida",
        "routes",
        "escape",
        "lucky",
        "scope",
        "pounce",
        "scaffold",
        "depth",
        "migrations",
        "pdf",
        "literal",
        "install",
    ],
)
def test_exported_compact_groups_are_portable(name):
    c = fixture(name)
    exporter = _Export("page.md", set())
    source = c.get("alt", c["new"])
    out = exporter.convert(source)
    assert not exporter.warnings
    assert out == _Export("page.md", set()).convert(c["old"])
    reader = MarkdownIt("commonmark")
    assert reader.render(out) == Markdown(profile="commonmark")(out)

    def fences(text):
        return [(t.info, t.content) for t in reader.parse(text) if t.type == "fence"]

    assert fences(out) == fences(source)
    if name == "lucky":
        assert "**Step 5 — Clean fill" in out and "**Step 6" not in out
        assert "<li><strong>htmx</strong>" in reader.render(out)
    if name == "scope":
        assert out.index("**Step 1") < out.index("> **Warning") < out.index("**Step 2")
    if name == "depth":
        assert "#### Before running" in out and "### This is a comment" in out
        assert "**Install**" in out and "**Check**" in out
    if name in ("kida", "routes", "escape"):
        assert "{icon=" not in out and "{badge=" not in out
    if name == "literal":
        assert out.rstrip() == source


def test_query_and_fragment_in_card_link():
    src = fixture("escape")["new"]
    exporter = _Export("docs/page.md", {"guide/_index.md"})
    out = exporter.convert(src)
    assert not exporter.warnings
    assert "../guide/_index.md?lang=en&mode=fast#install" in out
    assert '(Editor "Pro")' in out


def test_invalid_quote_fails_closed(tmp_path, monkeypatch, capsys):
    src = tmp_path / "in.md"
    src.write_text(fixture("invalid")["new"])
    out = tmp_path / "out.md"
    monkeypatch.setattr(sys, "argv", ["patitas.export", str(src), "-o", str(out), "--strict"])
    assert _main() == 1 and not out.exists()
    assert "in.md:2: cards at column 55" in capsys.readouterr().err
