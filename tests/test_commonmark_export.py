"""Portability tests for the standalone CommonMark export command."""

import json
import sys
from io import StringIO
from pathlib import Path

import pytest

from patitas._commonmark import _Export
from patitas.export import _main


def convert(source):
    exporter = _Export("guide.md", set())
    result = exporter.convert(source)
    assert exporter.warnings == []
    return result


@pytest.mark.commonmark
def test_preserve_commonmark_examples():
    path = Path(__file__).parent / "fixtures/commonmark_spec_0_31_2.json"
    for example in json.loads(path.read_text()):
        text = example["markdown"]
        assert _Export("guide.md", set()).convert(text) == text, example["example"]


def test_cards_and_title():
    result = convert("""---
title: Start
weight: 1
---

# Start

:::{cards}
:columns: 2

:::{card} Install
:link: /guide/
:badge: New
:description: Get the package

Keep this separate body.
:::{/card}

- [Learn](/learn/) {icon=book badge=Core}
  Tutorial
:::{/cards}
""")
    assert result.count("# Start") == 1
    assert "[Install](/guide/) (New) — Get the package" in result
    assert "Keep this separate body." in result
    assert "- [Learn](/learn/) (Core)\n  Tutorial" in result
    assert ":columns:" not in result


def test_nested_steps_tabs_and_literals():
    sample = '```python title="Python"\n:::{note}\n[[raw]]\n{ref}`literal`\n:::\n```'
    result = convert(
        """::::{steps}
:::{step} Prepare
:::{warning} Slow
Back up the data.
:::
:::{/step}
:::{step} Run
::::{code-tabs}
:sync: test

"""
        + sample
        + """
::::
:::{/step}
::::{/steps}
"""
    )
    assert "**Step 1 — Prepare**" in result and "**Step 2 — Run**" in result
    assert "> **Warning — Slow**\n>\n> Back up the data." in result
    assert "**Python**" in result and sample in result


def test_links_and_code_spans():
    literal = "``x ` [[outside|inside]]\n{doc}`foo` ``"
    result = convert(literal + " [[docs/intro|`Read()`]] and {ref}`Top <top>`")
    assert result == literal + " [`Read()`](/docs/intro/) and [Top](#top)"
    assert convert("    [[example]]\n") == "    [[example]]\n"
    assert convert("<!--\n[[private]]\n-->\n") == "<!--\n[[private]]\n-->\n"


def test_legacy_note_and_checklist():
    assert convert(":::tip[Title]\nText\n:::\n") == "> **Tip — Title**\n>\n> Text\n"
    assert (
        convert(":::{checklist} Start\n:show-progress:\n- [x] Done\n:::\n")
        == "**Start**\n\n- [x] Done\n"
    )


def test_unknown_block_is_literal_and_never_executes():
    raw = ":::{custom} Name\n```bash\nfoo\n```\n:::"
    exporter = _Export("input.md", set())
    assert exporter.convert(raw) == f"````text\n{raw}\n````\n"
    assert "input.md:1: custom" in exporter.warnings[0]


def test_generated_link_rejects_unsafe_scheme():
    exporter = _Export("input.md", set())
    assert "](" not in exporter.convert("[[javascript:bad|Read]]")
    assert exporter.warnings


@pytest.mark.parametrize(
    "source", [":::{tip}\nText", ":::{tip}\n:::{/note}", ":::{cards}\n:gap: a\n:gap: b\n:::"]
)
def test_bad_structure_stops_conversion(source):
    with pytest.raises(ValueError, match="line"):
        _Export("draft.md", set()).convert(source)


@pytest.mark.parametrize("after", ["", "\n```sh\necho ok\n```\n"])
def test_quoted_fence_keeps_wiki_example_literal(after):
    source = "> ```python\n> [[setup]]\n> ```\n" + after
    exporter = _Export("index.md", {"setup.md"})
    assert exporter.convert(source) == source
    assert not exporter.warnings


def test_nested_quote_closes_only_on_matching_fence():
    source = "> > ~~~~py\n> > ~~~\n> > [[setup]]\n> > ~~~~~\n"
    assert convert(source + "> [[setup]]\n") == source + "> [setup](/setup/)\n"


@pytest.mark.parametrize(
    "literal",
    [
        r"\` ` [[setup]] `",
        r"\``[[setup]]`",
        r"\\`[[setup]]`",
        r"`[[setup]]\`",
    ],
)
def test_backslash_only_escapes_an_opening_tick_outside_code(literal):
    assert convert(literal + " [[setup]]") == literal + " [setup](/setup/)"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (r"[Go](setup?next=\)#here)", r"[Go](setup.md?next=\)#here)"),
        ('[Go](setup "see [example](setup)")', '[Go](setup.md "see [example](setup)")'),
        ("[Go](<setup>)", "[Go](<setup.md>)"),
        ("[Go](setup?next=(help))", "[Go](setup.md?next=(help))"),
        ('[Go](setup(a) "Title")', '[Go](setup%28a%29.md "Title")'),
        ("[Go][ref]\n\n[ref]: setup", "[Go][ref]\n\n[ref]: setup.md"),
        ('[ref]:\n  </manual/setup/#go> "Title"', '[ref]:\n  <setup.md#go> "Title"'),
    ],
)
def test_export_link_destinations(source, expected):
    exporter = _Export("index.md", {"setup.md", "setup(a).md"}, "/manual")
    assert exporter.convert(source) == expected
    assert not exporter.warnings


def test_quoted_code_cannot_open_a_fence_in_following_prose():
    quote = "> ```python\n> - ~~~\n> [[setup]]\n> ```\n\n"
    assert convert(quote + "[[setup]]") == quote + "[setup](/setup/)"


def test_unclosed_quoted_fence_stops_at_the_end_of_the_quote():
    quote = "> ```python\n> [[setup]]\n\n"
    exporter = _Export("index.md", {"setup.md"})
    assert exporter.convert(quote + "[[setup]]") == quote + "[setup](setup.md)"
    assert "index.md:1: unclosed code fence" in exporter.warnings[0]


def test_non_links_are_not_partial_destinations():
    source = '[Go]({{< ref "docs/setup" >}}) and [text](setup and more)'
    exporter = _Export("index.md", {"setup.md"})
    assert exporter.convert(source) == source
    assert not exporter.warnings


def test_directory_query_links(tmp_path, monkeypatch, capsys):
    source = tmp_path / "source"
    source.mkdir()
    (source / "setup.md").write_text("# Install\n")
    (source / "_index.md").write_text(
        "[Setup](/manual/setup/?mode=quick#install)\n"
        "[Current](?view=all#top)\n"
        "[External](https://example.com/setup/?mode=quick#install)\n"
    )
    dest = tmp_path / "out"
    args = ["export", str(source), "-o", str(dest), "--base-path", "/manual", "--strict"]
    monkeypatch.setattr(sys, "argv", args)

    assert _main() == 0, capsys.readouterr().err
    assert (dest / "_index.md").read_text() == (
        "[Setup](setup.md?mode=quick#install)\n"
        "[Current](?view=all#top)\n"
        "[External](https://example.com/setup/?mode=quick#install)\n"
    )


def test_wiki_query_links():
    link = "[[setup?tag=a%2Fb&tag=c+d|Tags]]"
    exporter = _Export("guide.md", {"setup.md"})
    assert exporter.convert(link) == "[Tags](setup.md?tag=a%2Fb&tag=c+d)"
    assert not exporter.warnings
    assert convert(link) == "[Tags](/setup/?tag=a%2Fb&tag=c+d)"


def test_missing_page_with_query_blocks_strict_export(tmp_path, monkeypatch, capsys):
    source = tmp_path / "source"
    source.mkdir()
    (source / "guide.md").write_text("[Missing](missing?mode=quick#install)\n")
    dest = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", ["export", str(source), "-o", str(dest), "--strict"])

    assert _main() == 1
    error = capsys.readouterr().err
    assert "guide.md:1: no exported page for 'missing?mode=quick#install'" in error
    assert not dest.exists()


def test_directory_snapshot_and_stale_input(tmp_path, monkeypatch, capsys):
    root = tmp_path / "src"
    dest = tmp_path / "out"
    root.mkdir()
    (root / "start").mkdir()
    (root / "start/_index.md").write_text("[Home](/project/)")
    unresolved = ":::{child-cards}\n:columns: 2\n:::"
    original = "[[start#run|Run]]\n\n" + unresolved + "\n"
    page = root / "_index.md"
    page.write_text(original)
    args = ["export", str(root), "-o", str(dest), "--base-path", "/project", "--strict"]
    monkeypatch.setattr(sys, "argv", args)
    assert _main() == 1
    assert not dest.exists()
    assert "_index.md:3: child-cards" in capsys.readouterr().err
    snapshot = tmp_path / "resolved.json"
    snapshot.write_text(json.dumps({"_index.md": {unresolved: "- [Start](start/_index.md)"}}))
    args.extend(["--resolutions", str(snapshot)])
    assert _main() == 0
    assert (
        dest / "_index.md"
    ).read_text() == "[Run](start/_index.md#run)\n\n- [Start](start/_index.md)\n"
    assert (dest / "start/_index.md").read_text() == "[Home](../_index.md)"
    assert page.read_text() == original
    with pytest.raises(SystemExit):
        _main()
    args[3] = str(tmp_path / "again")
    page.write_text(original.replace("columns: 2", "columns: 3"))
    assert _main() == 1
    assert not Path(args[3]).exists()


def test_stdin(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["export", "-"])
    monkeypatch.setattr(sys, "stdin", StringIO(":::{note}\nHello\n:::\n"))
    assert _main() == 0
    assert capsys.readouterr().out == "> **Note**\n>\n> Hello\n"


def test_ambiguous_published_route_is_preserved_for_review():
    exporter = _Export("guides/start.md", {"guides/help.md", "guides/help/index.md"})
    source = "[Read](../help/?lang=en#top)"
    assert exporter.convert(source) == source
    assert len(exporter.warnings) == 1
    assert "ambiguous" in exporter.warnings[0] and "../help/?lang=en#top" in exporter.warnings[0]


@pytest.mark.parametrize(
    ("page", "url"),
    [
        ("guides/index.md", "../help/"),
        ("guides/_index.md", "../help/"),
        ("guides/start.md", "../help.md"),
        ("guides/start.md", "/help/"),
        ("guides/start.md", "../../../guides/help/"),
    ],
)
def test_published_routes_do_not_guess_files_or_index_slugs(page, url):
    exporter = _Export(page, {"guides/help.md"})
    assert exporter.target(url) == url
    assert len(exporter.warnings) == 1


def test_malformed_frontmatter_keeps_valid_siblings_and_checks_generated_links():
    exporter = _Export("guide.md", set())
    result = exporter.convert("""---
added: [First, {unsupported: entry}, Last]
cta_buttons:
  - {text: Unsafe, url: 'javascript:alert(1)'}
---
""")
    assert "First" in result and "Last" in result
    assert "](javascript:" not in result
    assert any("added" in warning for warning in exporter.warnings)
    assert any("unsupported link" in warning for warning in exporter.warnings)


def test_catalog_aliases_are_fallbacks_only():
    pages = {
        "docs/_index.md",
        "docs/examples/demo.md",
        "docs/examples/both.md",
        "examples/both.md",
        "docs/examples/demo/index.md.bak",
    }
    ex = _Export("docs/guide/page.md", pages, "/manual")
    assert ex.convert("[[examples/demo?x=1#part|Read]]") == "[Read](../examples/demo.md?x=1#part)"
    assert ex.target("/manual/docs.md?raw#top") == "../_index.md?raw#top"
    assert ex.target("examples/both", wiki=True) == "../../examples/both.md"
    assert not ex.warnings
    pages.add("docs.md")
    assert ex.target("/docs.md") == "../../docs.md"
    assert ex.target("/examples/demo") == "/examples/demo"
    assert ex.target("../docs.md") == "../docs.md"
    assert len(ex.warnings) == 2


def test_ambiguous_aliases_preserve_the_source_and_warn():
    ex = _Export("a.md", {"docs/index.md", "docs/_index.md", "docs/item.md", "docs/item/_index.md"})
    assert ex.target("/docs.md") == "/docs.md"
    assert ex.target("item", wiki=True) == "item"
    assert len(ex.warnings) == 2
    assert all("ambiguous" in w for w in ex.warnings)


def test_inline_term_snapshot_is_exact_and_never_replaces_literal_code():
    role = "{gterm}`Hypermedia`"
    ex = _Export("a.md", set(), resolutions={role: "**Hypermedia**"})
    assert ex.convert(f"A {role} term. `` {role} ``") == f"A **Hypermedia** term. `` {role} ``"
    assert not ex.warnings
    assert ex.convert("{gterm}`Changed`") == "\\{gterm}`Changed`"
    assert "unresolved role" in ex.warnings[0]
