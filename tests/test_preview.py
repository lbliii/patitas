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
