"""Ordinary prose skips work without changing inline or location semantics."""

import pytest

from patitas import Markdown
from patitas.location import SourceLocation
from patitas.nodes import Text
from patitas.parser import Parser


def test_plain_inline_preserves_original_span_and_whitespace(monkeypatch):
    def unexpected(*args):
        raise AssertionError("Plain text does not need delimiter matching")

    monkeypatch.setattr(Parser, "_process_emphasis", unexpected)
    span = SourceLocation(3, 4, 11, 23, source_file="guide.md")
    text = "  Qué tal? 中文  "
    assert Parser(text)._parse_inline(text, span) == (Text(location=span, content=text),)


@pytest.mark.parametrize("url", ["WwW.example.org", "HTtPs://example.org", "x_y@example.org"])
def test_mixed_prose_still_scans_for_links(url):
    source = f"**before** {url} and more"
    assert "<a href=" in Markdown(plugins=["autolinks"])(source)
    assert "<a href=" not in Markdown()(source)


@pytest.mark.parametrize(
    ("source", "cells"),
    [
        ("|a||中文 |", ["a", "", "中文 "]),
        (r"|a\|b|c|", ["a|b", "c"]),
        (r"|a\\|b|c|", [r"a\|b", "c"]),
        ("|", [""]),
        ("no table", None),
    ],
)
def test_table_cells_keep_empty_and_escaped_pipes(source, cells):
    assert Parser(source)._parse_table_row(source) == cells


def test_source_line_index_uses_character_offsets_and_resets():
    parser = Parser("👀あ\n\n猫\n")
    assert [parser._line_start_for_offset(i) for i in range(7)] == [0, 0, 0, 3, 4, 4, 6]
    parser._reinit("one line")
    assert parser._get_line_at(5) == "one line"
