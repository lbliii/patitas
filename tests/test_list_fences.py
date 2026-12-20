"""List fence boundaries, reduced from documentation with trailing link definitions."""

import pytest

from patitas import Markdown


@pytest.mark.parametrize("marker", ["```", "~~~"])
@pytest.mark.parametrize("indent", [3, 4])
@pytest.mark.parametrize("closed", [True, False])
def test_list_fence_preserves_following_links(marker: str, indent: int, closed: bool) -> None:
    pad = " " * indent
    ending = f"{pad}{marker}\n{pad}Read [guide].\n" if closed else ""
    source = (
        f"1. Run\n\n{pad}{marker}sh\n{pad}echo <hi>\n{ending}\nNext [guide].\n\n[guide]: /docs\n"
    )
    md = Markdown(profile="commonmark")
    expected = (
        "<ol>\n<li>\n<p>Run</p>\n"
        '<pre><code class="language-sh">echo &lt;hi&gt;\n'
        + ("" if closed else "\n")
        + "</code></pre>\n"
        + ('<p>Read <a href="/docs">guide</a>.</p>\n' if closed else "")
        + '</li>\n</ol>\n<p>Next <a href="/docs">guide</a>.</p>\n'
    )
    previous = md.parse(source)
    assert md.render(previous, source=source) == expected
    start = source.index("echo")
    changed = source.replace("echo", "print")
    assert md.parse_incremental(changed, previous, start, start + 4, 5) == md.parse(changed)


def test_nested_directive_ignores_delimiters_and_references_in_code() -> None:
    md = Markdown()
    source = "::::{note}\n:::{tip}\n~~~\n:::\n[x]: /hidden\n~~~\n:::\n::::\n\n[x]\n"
    html = md(source)
    assert "<pre><code>:::\n[x]: /hidden\n</code></pre>" in html
    assert html.endswith("</div>\n</div>\n<p>[x]</p>\n")


@pytest.mark.parametrize("before", ["Paragraph\n2. continuation", "- ", "- Item\n\nOutside."])
def test_non_item_does_not_limit_following_fence(before: str) -> None:
    source = f"{before}\n\n   ~~~\nplain\n   ~~~\n"
    assert Markdown(profile="commonmark")(source).endswith("<pre><code>plain\n</code></pre>\n")


def test_multiline_paragraph_after_list_fence_keeps_hard_break() -> None:
    source = "- Item\n\n  ~~~\n  hi\n  ~~~\n    a  \n    b\n"
    assert Markdown(profile="commonmark")(source).endswith("<p>a<br />\nb</p>\n</li>\n</ul>\n")


def test_sibling_items_can_each_end_with_an_unclosed_fence() -> None:
    source = "1. A\n\n   ~~~\n   [x]: /code\n\n2. B\n\n   ~~~\n   more\n\n[x]\n\n[x]: /ok\n"
    html = Markdown(profile="commonmark")(source)
    assert "<pre><code>[x]: /code\n\n</code></pre>" in html
    assert html.endswith(
        '<pre><code>more\n\n</code></pre>\n</li>\n</ol>\n<p><a href="/ok">x</a></p>\n'
    )
