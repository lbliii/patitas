"""Literal delimiters in Markdown reference definitions."""

import pytest
from markdown_it import MarkdownIt

from patitas import Markdown, parse, render
from patitas.nodes import Link


@pytest.mark.parametrize(
    "source",
    [
        '[x]\n\n[x]: /a|b "A|B"\n',
        '[a|b]\n\n[A|B]: /go "A | B"\n',
        '[x][|a|] ![alt][|a|]\n\n[|a|]: <a|b> "a|b"\n',
        '[x][a||b]\n\n[a||b]:\n  /one||two\n  "title|more"\n',
        "[a|b][]\n\n[a|b]: /a|b\n[A|B]: /ignored\n",
        '[a\\|b]\n\n[a\\|b]: /x\\|y "quoted\\|title"\n',
        "[go][a|b] [go][a]\n\n[a|b]: c\n[a]: b|c\n",
        '[go][x]\n\n[x]: /a%7Cb|c?x=1&y=2 "a|b & c"\n',
    ],
)
def test_pipes_are_data_in_reference_fields(source: str) -> None:
    expected = MarkdownIt().render(source)
    assert Markdown(profile="commonmark")(source) == expected
    assert render(parse(source), source=source) == expected


def test_quoted_reference_uses_the_original_field_boundaries() -> None:
    source = '[go][x|y]\n\n> [X|Y]: /url|path "Title | text"\n'
    assert Markdown()(source).startswith('<p><a href="/url%7Cpath" title="Title | text">go</a></p>')


def test_reference_fields_stay_in_the_ast_and_update_on_edit() -> None:
    source = '[go][a|b]\n\n[a|b]: /one|two "A | B"\n'
    md = Markdown()
    doc = md.parse(source)
    link = doc.children[0].children[0]
    assert isinstance(link, Link)
    assert (link.url, link.title) == ("/one|two", "A | B")
    pos = source.index("|two")
    changed = source.replace("|two", "|three")
    result = md.parse_incremental(changed, doc, pos, pos + 4, 6)
    assert result == md.parse(changed)
    assert 'href="/one%7Cthree"' in md.render(result, source=changed)
    assert link.url == "/one|two"
