"""A blank line must not consume the first marker of a nested list."""

import json
from pathlib import Path

import pytest
from markdown_it import MarkdownIt

from patitas import Markdown


@pytest.mark.parametrize("profile", [None, "commonmark", "patitas"])
@pytest.mark.parametrize("outer", ["1. ", "- ", "10. "])
@pytest.mark.parametrize("inner", ["- ", "1. ", "* "])
def test_first_marker_after_blank(profile, outer, inner):
    indent = " " * len(outer)
    src = f"{outer}Step\n\n{indent}{inner}first\n{indent}{inner}second\n{outer}Next\n"
    assert Markdown(profile=profile)(src) == MarkdownIt("commonmark").render(src)


def test_complete_lucky_cat_list_matches_second_reader():
    path = Path(__file__).parent / "fixtures/compact/lucky.json"
    text = json.loads(path.read_text())["portable"]
    result = Markdown(profile="commonmark")(text)
    assert "<li><strong>htmx</strong>" in result
    assert result == MarkdownIt("commonmark").render(text)
