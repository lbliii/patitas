"""Public syntax profiles, renderer boundaries and incremental editing."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from patitas import (
    DictParseCache,
    DirectiveRegistryBuilder,
    Markdown,
    ParseConfig,
    RoleRegistryBuilder,
    create_default_registry,
    from_json,
    get_parse_config,
    parse,
    parse_config_context,
    parse_incremental,
    render,
    to_dict,
    to_json,
)
from tests.test_commonmark_spec import SPEC_TESTS


@pytest.mark.commonmark
def test_commonmark_raw_html() -> None:
    md = Markdown(profile="commonmark")
    for case in SPEC_TESTS:
        source = case["markdown"]
        expected = case["html"]
        assert md(source) == expected, case["example"]
        doc = parse(source, profile="commonmark")
        assert render(doc, source=source, profile="commonmark") == expected, case["example"]


def test_strict_recognizes_only_commonmark() -> None:
    strict = Markdown(profile="commonmark", plugins=[])
    assert Markdown(profile="patitas")("# Title {#id}\n") == '<h1 id="id">Title</h1>\n'
    assert strict("# Title {#id}\n") == "<h1>Title {#id}</h1>\n"
    assert strict(":::{note}\n{kbd}`Ctrl`\n:::\n") == (
        "<p>:::{note}\n{kbd}<code>Ctrl</code>\n:::</p>\n"
    )
    assert strict("> {ref}`Link`") == "<blockquote>\n<p>{ref}<code>Link</code></p>\n</blockquote>\n"
    assert strict("~~strike~~") == "<p>~~strike~~</p>\n"
    assert (
        strict("<https://example.org>")
        == '<p><a href="https://example.org">https://example.org</a></p>\n'
    )
    assert strict("[^n]\n\n[^n]: /page\n") == '<p><a href="/page">^n</a></p>\n'


@pytest.mark.parametrize("profile", [None, "patitas"])
def test_public_extensions_and_literals(profile: str | None) -> None:
    md = Markdown(profile=profile)
    source = "# Setup\n\n:::{note}\nUse {kbd}`Ctrl`.\n:::\n"
    assert md(source) == Markdown()(source)
    assert 'class="admonition note"' in md(source)
    assert "<kbd>Ctrl</kbd>" in md(source)
    assert md(source) == render(parse(source, profile=profile), source=source, profile=profile)
    literal = "```md\n:::{note}\n{kbd}`Ctrl`\n:::\n```\n"
    assert md(literal) == Markdown(profile="commonmark")(literal)
    assert md("    {kbd}`Ctrl`\n") == "<pre><code>{kbd}`Ctrl`\n</code></pre>\n"
    assert md("`` {kbd}`Ctrl` ``") == "<p><code>{kbd}`Ctrl`</code></p>\n"
    assert md("~~strike~~") == "<p>~~strike~~</p>\n"


def test_incremental_inherits_editor_plugins_on_both_paths() -> None:
    registry = create_default_registry()
    md = Markdown(plugins=["strikethrough"], directive_registry=registry)
    old = md.parse("~~old~~\n")
    source = "~~new~~\n"
    for start in (2, -1):
        updated = parse_incremental(source, old, start, 5, 3, directive_registry=registry)
        assert md.render(updated, source=source) == md(source) == "<p><del>new</del></p>\n"
        assert md.parse_incremental(source, old, start, 5, 3) == md.parse(source)


@pytest.mark.parametrize(
    "name,value",
    [
        ("plugins", ["table"]),
        ("highlight", True),
        ("directive_registry", DirectiveRegistryBuilder().build()),
        ("role_registry", RoleRegistryBuilder().build()),
    ],
)
def test_conflicts_are_rejected_before_parsing(name: str, value: object) -> None:
    with pytest.raises(ValueError, match=f"{name}.*commonmark"):
        Markdown(profile="commonmark", **{name: value})


def test_bad_options_do_not_silently_change_syntax() -> None:
    with pytest.raises(ValueError, match="profile"):
        Markdown(profile="unexpected")
    with pytest.raises(ValueError, match="profile"):
        parse("text", profile="unexpected")
    with pytest.raises(ValueError, match="profile"):
        render(parse("text"), profile="unexpected")
    with pytest.raises(ValueError, match="misspelled"):
        Markdown(profile="patitas", plugins=["all", "misspelled"])
    with pytest.raises(ValueError, match="highlight"):
        render(parse("text"), profile="commonmark", highlight=True)
    with pytest.raises(ValueError, match="plugins"):
        ParseConfig(profile="commonmark", tables_enabled=True)


@pytest.mark.parametrize(
    "source",
    [
        ":::{note}\nHi\n:::\n",
        "**{kbd}`Esc`**",
        "> ~~old~~",
        "# Head {#id}",
        "- [x] ok",
        "$x$",
        "| A | B |\n|---|---|\n| x | y |",
        "[^note]\n\n[^note]: Hello",
    ],
)
def test_strict_renderer_rejects_extended_nodes(source: str) -> None:
    doc = Markdown(profile="patitas", plugins=["all"]).parse(source)
    with pytest.raises(ValueError, match="Reparse"):
        render(doc, profile="commonmark", source=source)


def test_patitas_reports_mismatched_closers_without_losing_text() -> None:
    md = Markdown(profile="patitas")
    source = ":::{note}\nHello\n:::{/tip}\n:::\n"
    with pytest.warns(UserWarning, match=r"guide.md:3:1: .*tip.*expected .*/note"):
        doc = md.parse(source, source_file="guide.md")
    assert ":::{/tip}" in md.render(doc, source=source)
    with pytest.warns(UserWarning, match="no open directive"):
        assert md(":::{/tip}\n") == "<p>:::{/tip}</p>\n"
    assert "{/tip}" not in Markdown()(source)
    assert ":::{/tip}" in Markdown(profile="commonmark")(source)


def test_unknown_syntax_stays_visible_and_escaped() -> None:
    md = Markdown(profile="patitas")
    source = ":::{unrecognized} Title\n:key: value\n<script>text</script>\n:::\n"
    with pytest.warns(UserWarning, match="unrecognized"):
        html = md(source)
    assert ":::{unrecognized} Title\n:key: value\n&lt;script&gt;text&lt;/script&gt;\n:::" in html
    assert "{other}`&lt;test&gt;`" in md("{other}`<test>`")
    assert "class=" not in md("\\{kbd}`Ctrl`")


def test_explicit_registries_replace_defaults_even_when_empty() -> None:
    md = Markdown(
        profile="patitas",
        directive_registry=DirectiveRegistryBuilder().build(),
        role_registry=RoleRegistryBuilder().build(),
    )
    assert "{kbd}`Ctrl`" in md("{kbd}`Ctrl`")
    with pytest.warns(UserWarning, match="unknown directive"):
        assert ":::{note}" in md(":::{note}\nHello\n:::\n")


def test_parse_cache_is_partitioned_by_profile_and_file() -> None:
    cache = DictParseCache()
    source = "# Hello\n"
    docs = []
    for profile in (None, "commonmark", "patitas"):
        md = Markdown(profile=profile)
        first, second = md.parse_many([source, source], cache=cache)
        assert first is second is parse(source, profile=profile, cache=cache)
        assert md.render(first, source=source) == md(source)
        docs.append(first)
    assert len({id(doc) for doc in docs}) == 3
    assert docs[0] == docs[1] == docs[2]
    assert set(to_dict(docs[2])) == {"_type", "children", "location"}
    for path in ("one.md", "two.md"):
        doc = parse(source, cache=cache, source_file=path)
        assert doc.location.source_file == doc.children[0].location.source_file == path


def test_same_name_custom_registries_do_not_share_trees() -> None:
    from patitas import directive
    from patitas.nodes import Directive

    cache = DictParseCache()
    source = ":::{widget}\nhello\n:::\n"
    for raw in (False, True):

        @directive("widget", preserves_raw_content=raw)
        def widget(node, children, sb):
            sb.append(children)

        registry = DirectiveRegistryBuilder().register(widget()).build()
        md = Markdown(profile="patitas", directive_registry=registry)
        doc = md.parse(source, cache=cache)
        block = doc.children[0]
        assert isinstance(block, Directive)
        assert block.raw_content == ("hello" if raw else None)
        assert md.parse(source, cache=cache) is not doc


def test_local_edit_keeps_locations_and_reuses_unaffected_blocks() -> None:
    md = Markdown(profile="patitas", plugins=["strikethrough"])
    before = "# Title\n\n~~old~~\n\nTail\n"
    after = before.replace("old", "longer")
    old = md.parse(before)
    start = before.index("old")
    edited = md.parse_incremental(after, old, start, start + 3, 6)
    assert edited == md.parse(after)
    assert edited.children[0] is old.children[0]
    assert md.render(edited, source=after) == md(after)


def test_profile_switch_or_unknown_settings_force_full_parse() -> None:
    source = ":::{note}\nHello\n:::\n\nLast\n"
    after = source.replace("Last", "Next")
    start = source.index("Last")
    old = Markdown(profile="patitas").parse(source)
    strict = Markdown(profile="commonmark")
    restored = from_json(to_json(old))
    assert restored == old
    for previous in (old, restored):
        updated = strict.parse_incremental(after, previous, start, start + 4, 4)
        assert updated == strict.parse(after)
    assert parse_incremental(after, old, start, start + 4, 4, profile="commonmark") == strict.parse(
        after
    )
    assert Markdown().parse_incremental(after, strict.parse(source), start, start + 4, 4) == parse(
        after
    )


@pytest.mark.parametrize("profile", ["commonmark", "patitas"])
def test_state_restored_on_nested_success_and_failure(profile: str) -> None:
    outer = ParseConfig(math_enabled=True)
    md = Markdown(profile=profile)

    def failing_sources():
        yield "# Start"
        parse("# Nested")
        assert get_parse_config().profile == profile
        raise RuntimeError("interrupted")

    with parse_config_context(outer):
        md.parse("# Start")
        assert get_parse_config() is outer
        with pytest.raises(RuntimeError, match="interrupted"):
            md.parse_many(failing_sources())
        assert get_parse_config() is outer


def test_concurrent_profiles_do_not_leak() -> None:
    strict = Markdown(profile="commonmark")
    rich = Markdown(profile="patitas", plugins=["strikethrough"])
    source = "# Hello\n\n~~old~~\n"
    after = source.replace("old", "new")
    start = source.index("old")

    def run(md: Markdown) -> str:
        old = md.parse(source)
        edited = md.parse_incremental(after, old, start, start + 3, 3)
        return md.render(edited, source=after)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run, [strict, rich] * 32))
    assert (
        results
        == [
            "<h1>Hello</h1>\n<p>~~new~~</p>\n",
            '<h1 id="hello">Hello</h1>\n<p><del>new</del></p>\n',
        ]
        * 32
    )


@pytest.mark.parametrize("body", ["> Line one\n> ~~old~~", "Line one\n~~old~~"])
def test_edit_past_first_token_reparses_the_whole_block(body: str) -> None:
    md = Markdown(profile="patitas", plugins=["strikethrough"])
    before = f"# Title\n\n{body}\n\nAfter\n"
    after = before.replace("old", "new")
    previous = md.parse(before)
    start = before.index("old")
    edited = md.parse_incremental(after, previous, start, start + 3, 3)
    assert edited == md.parse(after)
    assert edited.children[0] is previous.children[0]
    assert edited.children[-1] is previous.children[-1]
    assert "<del>new</del>" in md.render(edited, source=after)


def test_longer_edit_before_nested_quote_keeps_subparser_coordinates() -> None:
    md = Markdown(profile="commonmark")
    source = "First\n\n> Hi\n> - item\n"
    edited = "Longer" + source[5:]
    assert md.parse_incremental(edited, md.parse(source), 0, 5, 6) == md.parse(edited)


def test_incremental_fallback_respects_named_profile_and_plugin_override() -> None:
    source = "~~first~~\n\nold\n"
    edited = source.replace("old", "new")
    start = source.index("old")
    old = parse(source, profile="patitas", plugins=["strikethrough"])
    result = parse_incremental(edited, old, start, start + 3, 3, plugins=[])
    assert result == parse(edited, profile="patitas")
    assert result.children[0] != old.children[0]
    restored = from_json(to_json(old))
    md = Markdown(profile="patitas", plugins=["strikethrough"])
    updated = md.parse_incremental(edited, restored, start, start + 3, 3)
    assert updated == md.parse(edited)
    assert updated.children[0] is not restored.children[0]


def test_literal_regions_inside_directives() -> None:
    md = Markdown(profile="patitas")
    code = "{kbd}`Ctrl`\n:::{/tip}\n"
    for body in ("    " + code.replace("\n:::", "\n    :::"), "~~~\n" + code + "~~~\n"):
        html = md(":::{note}\n\n" + body + "\n:::\n")
        assert f"<pre><code>{code}</code></pre>" in html


def test_disabled_footnotes_allow_ordinary_reference_labels() -> None:
    source = "[^n]\n\n[^n]: /page\n"
    assert Markdown(profile="patitas")(source) == '<p><a href="/page">^n</a></p>\n'
    enabled = Markdown(profile="patitas", plugins=["footnotes"])
    # The plugin creates a local footnote target instead of an ordinary /page link.
    assert 'href="#fn-n"' in enabled(source)
    assert 'id="fn-n"' in enabled(source)
