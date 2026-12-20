"""The editor snapshot must agree with a fresh parse and render after every edit."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError

import pytest

from patitas import (
    DirectiveRegistryBuilder,
    HtmlRenderer,
    Markdown,
    Preview,
    RoleRegistryBuilder,
)
from tests.test_commonmark_spec import SPEC_TESTS


@pytest.fixture(autouse=True)
def default_icon_resolver(monkeypatch: pytest.MonkeyPatch) -> None:
    """Isolate preview eligibility from process-wide resolvers set by other tests."""
    monkeypatch.setattr("patitas.icons._icon_resolver", None)


def check(md: Markdown, snapshot: Preview, source: str, file: str | None = None) -> None:
    assert snapshot.source == source
    full = md.parse(source, source_file=file)
    assert snapshot.document == full
    assert snapshot.html == md.render(full, source=source)


@pytest.mark.commonmark
def test_strict_preview_matches_spec() -> None:
    md = Markdown(profile="commonmark")
    for case in SPEC_TESTS:
        assert md.preview(case["markdown"]).html == case["html"], case["example"]


@pytest.mark.parametrize("profile", [None, "commonmark", "patitas"])
@pytest.mark.parametrize("marker", ["~~~", "````"])
def test_duplicate_fences_with_unicode_and_escaping(profile: str | None, marker: str) -> None:
    md = Markdown(profile=profile)
    example = f'  {marker}html\n  <tag name="猫">&\n  [a]: /wrong\n  {marker}\n'
    source = "# Title\n\n" + example + "\n# Title\n\n" + example + "\n[a]\n\n[a]: /a|b\n"
    original = md.preview(source, source_file="guide.md")
    pos = source.rindex("猫")
    changed = original.edit(pos, pos + 1, "X")
    assert changed.document is original.document
    assert "&lt;tag name=&quot;X&quot;&gt;&amp;" in changed.html
    assert 'href="/a%7Cb"' in changed.html
    check(md, changed, source[:pos] + "X" + source[pos + 1 :], "guide.md")
    other = source.index("猫")
    again = changed.edit(other, other + 1, "Y")
    assert again.document is original.document
    check(md, again, changed.source.replace("猫", "Y"), "guide.md")
    check(md, original, source, "guide.md")
    with pytest.raises(FrozenInstanceError):
        original.source = "changed"


def test_mixed_edits_rebuild_offsets_and_preserve_footnotes() -> None:
    md = Markdown(plugins=["footnotes"])
    source = "note[^n]\n\n~~~\nalpha\n~~~\n\n[^n]: tail\n"
    preview = md.preview(source, source_file="file.md")
    for old, new, reuse in [
        ("a", "猫", True),
        ("note", "new note", False),
        ("l", "X", True),
        ("~~~\n猫", "~~~py\n猫", False),
        ("X", "<", False),
        ("p", "b", False),  # Info string.
        ("h", "Z", True),
        ("~~~\n\n", "", False),  # Now the fence extends to EOF.
        ("t", "T", False),  # Prose before the fence.
        ("ail", "XYZ", False),
        ("Y", "Q", True),
    ]:
        pos = source.index(old)
        source = source.replace(old, new, 1)
        previous = preview
        preview = previous.edit(pos, pos + len(old), new)
        assert (preview.document is previous.document) is reuse
        check(md, preview, source, "file.md")


@pytest.mark.parametrize(
    "source",
    [
        "> ```\n> hello\n> ```\n",
        "- item\n\n  ~~~\n  hello\n  ~~~\n",
        "    hello\n",
        "~~~hello\n~~~\n",
        "~~~\n~~~\n\nhello\n",
        "```\nfirst\n```\n\nhello\n\n```\nlast\n```\n",
        ":::{note}\nhello\n:::\n",
    ],
)
def test_edits_outside_top_level_content_rebuild(source: str) -> None:
    md = Markdown()
    old = md.preview(source)
    i = source.index("hello")
    updated = old.edit(i, i + 1, "X")
    assert updated.document is not old.document
    check(md, updated, source.replace("hello", "Xello"))


def test_insert_and_delete_closer() -> None:
    md = Markdown()
    old = md.preview("~~~\nhello")
    closed = old.edit(len(old.source), len(old.source), "\n~~~\n\n# Title")
    check(md, closed, old.source + "\n~~~\n\n# Title")
    opened = closed.edit(10, 13, "")
    check(md, opened, old.source + "\n\n\n# Title")
    updated = opened.edit(8, 9, "X")
    assert updated.document is opened.document
    check(md, updated, opened.source.replace("hello", "hellX"))


@pytest.mark.parametrize(
    "md",
    [
        Markdown(highlight=True),
        Markdown(role_registry=RoleRegistryBuilder().build(), profile="patitas"),
        Markdown(directive_registry=DirectiveRegistryBuilder().build(), profile="patitas"),
    ],
)
def test_external_renderers_rebuild(md: Markdown) -> None:
    original = md.preview("~~~\nabc\n~~~")
    updated = original.edit(4, 5, "X")
    assert updated.document is not original.document
    check(md, updated, "~~~\nXbc\n~~~")


def test_resolver_installed_between_edits(monkeypatch: pytest.MonkeyPatch) -> None:
    md = Markdown()
    previous = md.preview("~~~\nabc\n~~~")
    monkeypatch.setattr("patitas.icons._icon_resolver", lambda name: None)
    changed = previous.edit(5, 6, "X")
    assert changed.document is not previous.document
    check(md, changed, "~~~\naXc\n~~~")
    # A snapshot built with external callbacks stays ineligible after removal.
    monkeypatch.setattr("patitas.icons._icon_resolver", None)
    rebuilt = changed.edit(5, 6, "Y")
    assert rebuilt.document is not changed.document
    check(md, rebuilt, "~~~\naYc\n~~~")


def test_range_validation() -> None:
    snapshot = Markdown().preview("abc")
    for start, end in [(-1, 0), (1, 0), (3, 4)]:
        with pytest.raises(ValueError, match="edit range"):
            snapshot.edit(start, end, "")


def test_concurrent_edits_leave_snapshot_and_render_context_intact() -> None:
    md = Markdown()
    source = "# Shared\n\n~~~\nabc\n~~~"
    snapshot = md.preview(source)
    pos = source.index("abc")

    def edit(letter: str) -> None:
        renderer = HtmlRenderer()
        renderer.render(md.parse("# " + letter))
        before = renderer.get_headings()
        updated = snapshot.edit(pos, pos + 1, letter)
        rebuilt = updated.edit(0, 0, "# Other\n\n")
        assert renderer.get_headings() == before
        assert updated.document is snapshot.document
        check(md, updated, source.replace("abc", letter + "bc"))
        check(md, rebuilt, "# Other\n\n" + updated.source)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(edit, "XYZ猫" * 4))
    check(md, snapshot, source)


@pytest.mark.parametrize("profile", [None, "commonmark", "patitas"])
def test_paragraph_preview_reuses_neighbors_and_links(profile: str | None) -> None:
    md = Markdown(profile=profile)
    paragraph = "See **this** [guide][doc] & more.\nRead `examples` later."
    source = f"# Guide\n\n{paragraph}\n\n{paragraph}\n\n~~~\ncode\n~~~\n\n[doc]: /one|two\n"
    original = md.preview(source, source_file="guide.md")
    current = original
    for word, letter, index in [
        ("examples", "猫", 2),
        ("guide", "Ω", 2),
        ("this", "X", 2),
        ("code", "Y", 3),
    ]:
        pos = source.rindex(word) + 1
        previous = current
        current = previous.edit(pos, pos + 1, letter)
        source = source[:pos] + letter + source[pos + 1 :]
        for i, block in enumerate(previous.document.children):
            if i != index:
                assert block is current.document.children[i]
        if index == 2:
            assert previous.document.children[index] is not current.document.children[index]
        else:
            assert previous.document is current.document
        check(md, current, source, "guide.md")
        assert current.html.count('href="/one%7Ctwo"') == 2
        assert current.html.count("&amp;") == 2
    check(md, original, original.source, "guide.md")


def test_reference_label_changes_and_hidden_definitions() -> None:
    md = Markdown()
    source = "# A\n\nRead [cat] or [dog].\n\n[cat]: /red\n[cot]: /tan\n[dog]: /brown\n"
    original = md.preview(source)
    i = source.index("cat") + 1
    changed = original.edit(i, i + 1, "o")
    assert changed.document.children[0] is original.document.children[0]
    assert 'href="/tan"' in changed.html
    check(md, changed, source.replace("[cat]", "[cot]", 1))
    # A change to an invisible definition must update all dependents.
    i = changed.source.index("tan") + 1
    updated = changed.edit(i, i + 1, "i")
    assert 'href="/tin"' in updated.html
    check(md, updated, changed.source.replace("tan", "tin"))
    # Removing a match changes HTML length and invalidates the recorded spans.
    i = updated.source.index("cot") + 1
    missing = updated.edit(i, i + 1, "u")
    assert "[cut]" in missing.html
    check(md, missing, updated.source.replace("[cot]", "[cut]", 1))


def test_reference_context_before_nested_definition() -> None:
    md = Markdown()
    source = "Read [cat] again.\n\n> - item\n>\n>   [cat]: /dog\n\nSee [cat]."
    original = md.preview(source)
    i = source.index("again") + 1
    updated = original.edit(i, i + 1, "X")
    check(md, updated, source.replace("again", "aXain"))
    assert updated.html.count('href="/dog"') == original.html.count('href="/dog"')


def test_updated_url_length_reindexes_following_fence() -> None:
    md = Markdown()
    source = "Read [guide](/path).\n\n~~~\nword\n~~~\n"
    before = md.preview(source)
    i = source.index("path") + 1
    changed = before.edit(i, i + 1, "猫")
    assert "%E7%8C%AB" in changed.html
    check(md, changed, source.replace("path", "p猫th"))
    i = source.index("word") + 1
    updated = changed.edit(i, i + 1, "a")
    assert updated.document is changed.document
    check(md, updated, changed.source.replace("word", "ward"))


@pytest.mark.parametrize(
    "line",
    [
        "word <span>html</span>",
        "first\n  word with indentation",
        "word\twith tabs",
        "word\r\nnext",
        "word" + "a" * 4096,
        "> word",
        "- word",
        ":::{note}\nword\n:::",
        "## word",
    ],
)
def test_uncertain_paragraph_boundaries_rebuild(line: str) -> None:
    md = Markdown()
    source = "# Head\n\n" + line + "\n\nTail\n"
    before = md.preview(source)
    i = source.index("word") + 1
    changed = before.edit(i, i + 1, "a")
    assert changed.document.children[0] is not before.document.children[0]
    check(md, changed, source.replace("word", "ward"))


def test_mixed_paragraph_edits() -> None:
    md = Markdown()
    source = "# Heading\n\nSample text here.\n\nTail\n"
    current = md.preview(source)
    for old, new, local in [
        ("amp", "amply", False),
        ("ly", "", False),
        ("S", "s", False),
        ("a", "X", True),
        ("X", "&", False),
        ("text", "**text**", False),
        ("x", "猫", True),
        ("here", "here\n\nnew block", False),
        ("lock", "", False),
    ]:
        i = source.index(old, source.index("\n\n") + 2)
        previous = current
        current = current.edit(i, i + len(old), new)
        source = source[:i] + new + source[i + len(old) :]
        assert (current.document.children[0] is previous.document.children[0]) is local
        check(md, current, source)


def test_preview_with_footnotes_rebuilds_paragraph() -> None:
    md = Markdown(plugins=["footnotes"])
    source = "# Title\n\nRead [^cat]\n\n[^cat]: First\n\n[^cot]: Second\n"
    old = md.preview(source)
    i = source.index("cat") + 1
    updated = old.edit(i, i + 1, "o")
    assert updated.document.children[0] is not old.document.children[0]
    check(md, updated, source.replace("cat", "cot", 1))


def test_concurrent_paragraph_edits_preserve_reference_tables() -> None:
    md = Markdown()
    originals = [
        md.preview(f"# Title\n\nSee [cat] and [cot].\n\n[cat]: /{n}a\n[cot]: /{n}b\n")
        for n in range(2)
    ]

    def edit(n: int) -> None:
        original = originals[n % 2]
        i = original.source.index("cat") + 1
        changed = original.edit(i, i + 1, "o")
        assert changed.document.children[0] is original.document.children[0]
        assert changed.html.count(f'href="/{n % 2}b"') == 2
        check(md, changed, original.source.replace("cat", "cot", 1))

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(edit, range(16)))


@pytest.mark.commonmark
def test_strict_word_edits_match_fresh_commonmark_rendering() -> None:
    md = Markdown(profile="commonmark")
    for case in SPEC_TESTS:
        source = case["markdown"]
        original = md.preview(source)
        for i in range(1, len(source) - 1):
            if source[i - 1 : i + 2].isalpha():
                changed = original.edit(i, i + 1, "猫")
                check(md, changed, source[:i] + "猫" + source[i + 1 :])


def test_paragraph_render_context_and_configuration_are_isolated() -> None:
    from patitas import ParseConfig, get_parse_config, parse_config_context

    md = Markdown()
    snapshot = md.preview("# Title\n\n~~sample~~")
    renderer = HtmlRenderer()
    renderer.render(md.parse("# Prior"))
    headings = renderer.get_headings()
    i = snapshot.source.index("sample") + 1
    other = ParseConfig(strikethrough_enabled=True)
    with parse_config_context(other):
        updated = snapshot.edit(i, i + 1, "X")
        assert get_parse_config() is other
        assert renderer.get_headings() == headings
    assert updated.document.children[0] is snapshot.document.children[0]
    check(md, updated, snapshot.source.replace("sample", "sXmple"))
