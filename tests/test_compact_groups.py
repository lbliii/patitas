"""Grouping is local to direct peers inside Patitas documentation blocks."""

import json
from pathlib import Path

import pytest

from patitas import Directive, Heading, Markdown, from_json, to_json
from patitas.nodes import FencedCode
from patitas.text import extract_text


def sample(name):
    return json.loads((Path(__file__).parent / f"fixtures/compact/{name}.json").read_text())


@pytest.mark.parametrize(
    "key", ["migrations", "lucky", "scope", "pounce", "scaffold", "pdf", "depth"]
)
def test_explicit_and_heading_pairs(key):
    c = sample(key)
    src = c.get("alt", c["new"])
    md = Markdown(profile="patitas")
    doc = md.parse(src, source_file="guide.md")
    assert doc == from_json(to_json(doc))
    group = doc.children[0]
    explicit = md.parse(c["old"]).children[0]
    for child, original in zip(group.children, explicit.children, strict=True):
        assert isinstance(child, Directive)
        assert child.title == original.title
        assert child.location.source_file == "guide.md"
        assert src[child.location.offset :].startswith("### ")
        assert [type(b) for b in child.children] == [type(b) for b in original.children]
        assert extract_text(child, source=src) == extract_text(original, source=c["old"])
    assert md(c["old"]) == md(src)
    if key == "lucky":
        assert len(group.children) == 5
        assert group.children[-1].children[-1].name == "dropdown"
        assert "{% fragment positions_oob %}" in md(src)
    if key == "migrations":
        assert doc.children[1].name == "warning"
    if key == "depth":
        heading, code = group.children[0].children
        assert isinstance(heading, Heading) and heading.level == 4
        assert isinstance(code, FencedCode) and "### This is a comment" in code.get_code(src)


def test_warning_scope_changes_on_edit():
    c = sample("scope")
    md = Markdown(profile="patitas")
    old = md.parse(c["alt"])
    new = c["edit"]["alt"]
    updated = md.parse_incremental(new, old, 0, len(c["alt"]), len(new))
    assert updated == md.parse(new)
    for index, doc in enumerate([old, updated]):
        steps = doc.children[0].children
        assert [
            i
            for i, s in enumerate(steps)
            if any(isinstance(b, Directive) and b.name == "warning" for b in s.children)
        ] == [index]


def test_synchronized_code_tabs_and_literal_samples():
    md = Markdown(profile="patitas")
    src = sample("install")["old"]
    group = md.parse(src).children[0]
    assert [t.title for t in group.children] == ["uv", "pip", "From source"]
    assert 'data-sync="install"' in md(src)
    assert "uv sync --group dev" in md(src)
    literal = sample("literal")["old"]
    assert md(literal) == Markdown(profile="commonmark")(literal)


def test_alias_and_nested_admonition_are_scoped():
    src = "::::{tab-set}\n## A\n:::{warning}\n## Inner\n:::\n## B\nOK\n::::{/tab-set}\n\n## Outside"
    md = Markdown(profile="patitas")
    group, outer = md.parse(src).children
    assert [t.title for t in group.children] == ["A", "B"]
    assert group.children[0].children[0].children[0].level == 2
    assert isinstance(outer, Heading)
    assert 'id="outside"' in md(src) and 'id="a"' not in md(src)
    assert 'id="a"' in Markdown()(":::{tabs}\n## A\n:::")


@pytest.mark.parametrize(
    "body",
    [
        "Intro\n### A",
        "### A\n## B",
        "### A\n:::{tab} B\n:::{/tab}",
        "### A {#id}",
        "### [Click](/go)",
        "### **[Click](/go)**",
        "### ",
    ],
)
def test_ambiguous_tabs_keep_source(body):
    md = Markdown(profile="patitas")
    src = "::::{tabs}\n" + body + "\n::::{/tabs}"
    with pytest.warns(UserWarning, match=r"guide.md:\d+:\d+: tabs"):
        doc = md.parse(src, source_file="guide.md")
    assert doc.children[0].raw_content == src
    assert md.render(doc, source=src).startswith("<pre><code>")


def test_agent_text_keeps_warning_boundaries_and_card_destinations():
    from patitas import render_llm, sanitize
    from patitas.sanitize import allow_url_schemes

    md = Markdown(profile="patitas")
    source = sample("scope")["alt"]
    result = render_llm(md.parse(source), source=source)
    assert result.index("[step:") < result.index("[warning]") < result.index("[/step]")
    src = sample("kida")["new"]
    cards = render_llm(md.parse(src))
    assert "[card: Build Typed Components] (/docs/usage/components/) Core" in cards
    src = ":::{cards}\n- [Read](http://example.org/)\n:::"
    clean = sanitize(md.parse(src), policy=allow_url_schemes("https"))
    assert "example.org" not in render_llm(clean) and "href=" not in md.render(clean)
    assert "Read" in render_llm(clean)
    assert "[note]" not in render_llm(Markdown().parse(":::{note}\nBody\n:::"))


def test_nested_steps_and_tabs_and_example():
    md = Markdown(profile="patitas")
    src = ":::{tabs}\n### A\n::::{steps}\n### First\nx\n### Next\ny\n::::{/steps}\n### B\nz\n:::"
    group = md.parse(src).children[0]
    assert len(group.children) == 2
    assert [s.title for s in group.children[0].children[0].children] == ["First", "Next"]
    path = Path(__file__).parents[1] / "examples/directives/compact.md"
    html = md(path.read_text())
    assert '<ol class="steps">' in html and html.count("data-tab-target=") == 2
    assert html.count('<article class="card"') == 2 and '<h4 id="expected-output">' in html
