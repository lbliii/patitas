"""The public loss table and executable examples must cover the same built-ins."""

import re
from pathlib import Path

import pytest
from markdown_it import MarkdownIt

from patitas._commonmark import _Export
from patitas.directives.registry import create_default_registry as directives
from patitas.plugins import BUILTIN_PLUGINS
from patitas.roles.registry import create_default_registry as roles

GUIDE = Path(__file__).parents[1] / "site/content/docs/directives/export.md"
CALLOUTS = {
    "note",
    "tip",
    "warning",
    "danger",
    "error",
    "info",
    "example",
    "success",
    "caution",
    "seealso",
}
GROUPS = {"container", "div", "tabs", "tab-set", "tab", "tab-item", "dropdown", "details"}
# Source and expected portable spelling, including distinctions that would disappear
# if a role were reduced to just its argument.
ROLES = {
    "ref": ("{ref}`Top <top>`", "[Top](#top)"),
    "doc": ("{doc}`Setup <setup?x=1#go>`", "[Setup](setup.md?x=1#go)"),
    "kbd": ("{kbd}`Ctrl+K`", "`Ctrl+K`"),
    "math": ("{math}`x^2`", "`x^2`"),
    "abbr": ("{abbr}`HTML (HyperText Markup Language)`", "`HTML (HyperText Markup Language)`"),
    "sub": ("H{sub}`2`O", "H\\_`2`O"),
    "sup": ("x{sup}`2`", "x^`2`"),
    "icon": ("{icon}`check`", "icon: `check`"),
}
PLUGINS = {
    "autolinks": "https://example.org/",
    "table": "| Item | Value |\n| --- | --- |\n| Price | 10 |",
    "strikethrough": "~~old~~",
    "math": "$x^2$",
    "task_lists": "- [x] Done\n- [ ] Pending",
    "footnotes": "See[^a].\n\n[^a]: Definition",
}


@pytest.mark.parametrize(
    ("kind", "registered", "examples"),
    [
        ("Directive", directives().names, CALLOUTS | GROUPS),
        ("Role", roles().names, set(ROLES)),
        ("Plugin", set(BUILTIN_PLUGINS), set(PLUGINS)),
    ],
)
def test_every_builtin_has_a_documented_export_and_executable_example(kind, registered, examples):
    rows = [
        line.split("|") for line in GUIDE.read_text().splitlines() if line.startswith(f"| {kind} |")
    ]
    names = []
    for row in rows:
        assert len(row) == 6 and row[3].strip() and row[4].strip(), row
        names.extend(re.findall(r"`([\w-]+)`", row[2]))
    assert sorted(names) == sorted(registered)
    assert examples == registered


def convert(source):
    exporter = _Export("guide.md", {"guide.md", "setup.md"})
    result = exporter.convert(source)
    assert not exporter.warnings
    return result


@pytest.mark.parametrize("name", sorted(CALLOUTS | GROUPS))
def test_builtin_directive_keeps_content_and_label(name):
    result = convert(f":::{{{name}}} Title\nBody\n:::")
    if name in CALLOUTS:
        label = "See also" if name == "seealso" else name.capitalize()
        assert result == f"> **{label} — Title**\n>\n> Body\n"
    else:
        assert result == "**Title**\n\nBody\n"


@pytest.mark.parametrize("name", ["dropdown", "details"])
def test_disclosure_keeps_description_badge_and_nested_content(name):
    result = convert(f"""::::{{{name}}} Details
:description: Read [[setup|the guide]]
:badge: Beta

:::{{warning}}
Save first.
:::
::::
""")
    assert (
        result
        == "**Details (Beta)**\n\nRead [the guide](setup.md)\n\n> **Warning**\n>\n> Save first.\n"
    )


@pytest.mark.parametrize("name", sorted(ROLES))
def test_builtin_role(name):
    source, expected = ROLES[name]
    assert convert(source) == expected
    literal = f"``{source}``" if not source.endswith("`") else f"`` {source} ``"
    assert convert(literal) == literal


@pytest.mark.parametrize("name", sorted(PLUGINS))
def test_plugin_content_survives_in_a_commonmark_reader(name):
    source = PLUGINS[name]
    expected = source.replace("[^a]:", r"\[^a]:")
    assert convert(source) == expected
    if name == "footnotes":
        html = MarkdownIt("commonmark").render(expected)
        assert "<a " not in html
        assert "[^a]: Definition" in html


def test_footnote_definition_keeps_links_without_rewriting_literal_examples():
    literal = "```md\n[^a]: literal\n```\n"
    source = "See[^a].\n\n  [^a]: [Read](setup)\n\n" + literal
    assert convert(source) == "See[^a].\n\n  \\[^a]: [Read](setup.md)\n\n" + literal


def test_list_table_keeps_each_cell_in_its_row():
    source = """:::{list-table} Prices
:header-rows: 1

* - Item
  - Price
* - Tea
  - 10
:::
"""
    tokens = MarkdownIt("commonmark").parse(convert(source))
    assert [(t.level, t.content) for t in tokens if t.type == "inline"] == [
        (1, "**Prices**"),
        (5, "Item"),
        (5, "Price"),
        (5, "Tea"),
        (5, "10"),
    ]
    assert sum(t.type == "list_item_open" and t.level == 1 for t in tokens) == 2


@pytest.mark.parametrize("name", ["since", "changed", "deprecated"])
def test_version_notices_keep_the_version_and_body(name):
    assert convert(f":::{{{name}}} 2.1\nUse `setup`.\n:::") == (
        f"**{name.capitalize()} 2.1**\n\nUse `setup`.\n"
    )


@pytest.mark.parametrize(
    "name", ["include", "literalinclude", "glossary", "child-cards", "related"]
)
def test_generated_blocks_require_exact_static_markdown(name):
    source = f":::{{{name}}}\n:::"
    unresolved = _Export("guide.md", set())
    assert unresolved.convert(source) == f"```text\n{source}\n```\n"
    assert unresolved.warnings == [f"guide.md:1: {name}: needs a snapshot, kept as literal source"]
    resolved = _Export("guide.md", set(), resolutions={source: "Static text."})
    assert resolved.convert(source) == "Static text.\n"
    assert not resolved.warnings
