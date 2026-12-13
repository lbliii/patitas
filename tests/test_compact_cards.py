"""Regression cases for the explicit and compact cards in the gallery."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from patitas import (
    DictParseCache,
    Directive,
    DirectiveRegistryBuilder,
    List,
    Markdown,
    from_json,
    parse,
    parse_incremental,
    render,
    to_json,
)


def sample(name):
    return json.loads((Path(__file__).parent / f"fixtures/compact/{name}.json").read_text())


@pytest.mark.parametrize("name", ["kida", "routes", "escape"])
def test_gallery_pairs_have_identical_html(name):
    pair = sample(name)
    md = Markdown(profile="patitas")
    src = pair["new"]
    doc = md.parse(src, source_file="guide.md")
    assert md(pair["old"]) == md(src) == md.render(from_json(to_json(doc)), source=src)
    assert render(parse(src, profile="patitas"), profile="patitas", source=src) == md(src)
    cards = doc.children[0].children
    for card in cards:
        assert card.name == "card"
        assert card.location.source_file == "guide.md"
        assert src[card.location.offset : card.location.end_offset].startswith("- [")
    if name == "escape":
        assert cards[0].options.badge == 'Editor "Pro"'
        assert cards[0].options.link == pair["meaning"]["href"]
        assert "?lang=en&amp;mode=fast#install" in md(src)
    else:
        for card, expected in zip(cards, pair["meaning"]["cards"], strict=True):
            assert (card.title, card.options.link, card.options.icon) == (
                expected["label"],
                expected["href"],
                expected["icon"],
            )
            assert card.options.badge == (expected["badge"] or "")


def test_explicit_body_and_nested_list():
    md = Markdown(profile="patitas")
    assert "href=" not in md(sample("no-link")["old"])
    src = (
        ":::{cards}\n- [One](/one)\n  First **item**\n\n  - sub\n  - another\n\n- [Two](/two)\n:::"
    )
    cards = md.parse(src).children[0].children
    assert len(cards) == 2 and isinstance(cards[0].children[1], List)
    assert "<strong>item</strong>" in md(src)
    assert "<li>sub</li>" in md(src)
    assert "<li>another</li>" in md(src)
    assert "<p>More</p>" in md(
        ":::{cards}\n:::{card} Rich\n:::{note}\nMore\n:::\n:::{/card}\n:::{/cards}"
    )


def test_profile_boundaries_and_cache():
    src = sample("kida")["new"]
    cache = DictParseCache()
    modes = [Markdown(), Markdown(profile="commonmark"), Markdown(profile="patitas")]
    for md in modes:
        doc = md.parse(src, cache=cache)
        assert md.parse(src, cache=cache) is doc
        assert ('class="cards"' in md(src)) == (md.profile == "patitas")
        assert isinstance(md.parse(sample("outside")["old"]).children[0], List)
    custom = Markdown(profile="patitas", directive_registry=DirectiveRegistryBuilder().build())
    with pytest.warns(UserWarning, match="unknown directive"):
        assert "<article" not in custom(src)
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda md: md(src), modes * 6)) == [md(src) for md in modes] * 6
    md = modes[-1]
    edited = sample("kida")["edit"]["new"]
    start = src.index("./get-started/")
    assert parse_incremental(
        edited, md.parse(src), start, start + len("./get-started/"), len("./reference/api/")
    ) == md.parse(edited)
    assert md.parse_many([src, edited]) == [md.parse(src), md.parse(edited)]


@pytest.mark.parametrize(
    "line",
    [
        "- No link",
        "- [Empty]()",
        "- [Bad](javascript:bad)",
        "- [A](/a) {other=red}",
        "- [A](/a) {icon=x icon=y}",
        "- [A](/a) text {badge=B}",
        "- [A](/a) [B](/b) {icon=x}",
    ],
)
def test_invalid_cards_are_located_and_visible(line):
    src = f":::{{cards}}\n{line}\n:::"
    md = Markdown(profile="patitas")
    with pytest.warns(UserWarning, match=r"guide.md:2:\d+: cards"):
        doc = md.parse(src, source_file="guide.md")
    assert isinstance(doc.children[0], Directive)
    assert doc.children[0].raw_content == src
    assert md.render(doc, source=src).startswith("<pre><code>")


def test_malformed_quote_and_escaped_metadata():
    md = Markdown(profile="patitas")
    src = sample("invalid")["new"]
    with pytest.warns(UserWarning, match="2:55: cards: Unclosed badge"):
        assert "Editor" in md(src)
    safe = md(':::{cards}\n- [A](/) {icon="x\\" onclick=\\"1" badge="<b>"}\n:::')
    assert "&lt;b&gt;" in safe and ' onclick="1"' not in safe
